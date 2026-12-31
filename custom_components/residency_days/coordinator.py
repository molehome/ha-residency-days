"""Sampling and recalculation for one tracked person."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
import logging
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_LATITUDE, ATTR_LONGITUDE, STATE_HOME
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from . import geo
from .const import (
    ATTR_COUNTRY_KEYS,
    ATTR_TZ_KEYS,
    CHANGE_CHECK_SECONDS,
    CONF_CITIZENSHIPS,
    CONF_FACTS,
    CONF_FACTS_BY_YEAR,
    CONF_GAP_HOURS,
    CONF_PERSON,
    CONF_RULES,
    CONF_SOURCE,
    CONF_SUGGEST_DAYS,
    CONF_TAX_COUNTRIES,
    DEFAULT_GAP_HOURS,
    DEFAULT_SUGGEST_DAYS,
    DOMAIN,
    FLIGHT_ALTITUDE_M,
    FLIGHT_SPEED_MS,
    MAX_GAP_HOURS,
    MAX_GPS_ACCURACY_M,
    MIN_RECORD_SPACING_MINUTES,
    SAMPLE_INTERVAL_MINUTES,
    STALE_AWAY_HOURS,
    STALE_HOME_HOURS,
    TRACKER_SETTLE_SECONDS,
)
from .engine.evaluate import Evaluator, RuleResult
from .engine.facts import derive_facts, merge_facts, rules_for_country
from .engine.rules import Rule
from .engine.timeline import DayRecord, Observation, build_days
from .store import Store

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class PersonData:
    """What the entities read."""

    country: str | None
    country_since: datetime | None
    last_seen: datetime | None
    source: str | None
    gap: bool
    today: date
    source_stale: bool = False
    last_heard: datetime | None = None
    # The look-back picker: one jurisdiction for one tax year, chosen with the select entities.
    years: list[int] = field(default_factory=list)
    picked_rule: str | None = None
    picked_year: int | None = None
    picked: RuleResult | None = None
    picked_country_days: dict[str, int] = field(default_factory=dict)
    results: dict[str, RuleResult] = field(default_factory=dict)
    tracking_start: date | None = None
    country_days: dict[str, int] = field(default_factory=dict)


def _attr(state: State, keys: tuple[str, ...]) -> Any:
    lowered = {str(k).lower().replace("_", " "): v for k, v in state.attributes.items()}
    for key in keys:
        value = lowered.get(key.replace("_", " "))
        if value not in (None, "", "unknown"):
            return value
    return None


def _valid_zone(tz: Any) -> bool:
    if not isinstance(tz, str) or not tz or tz.lower() == "null":
        return False
    try:
        ZoneInfo(tz)
    except (ValueError, KeyError):
        return False
    return True


def last_heard(hass: HomeAssistant, state: State | None) -> datetime | None:
    """When the source's phone was last heard from.

    The newest report from the source, its active device tracker, or any other entity on that tracker's device
    (a battery sensor, say), so a phone sitting still in a hotel isn't mistaken for a silent one.
    """
    if state is None:
        return None
    times = [state.last_reported]
    trackers = [state.entity_id] if state.domain == "device_tracker" else []
    if isinstance(src := state.attributes.get("source"), str):
        trackers.append(src)
    ent_reg = er.async_get(hass)
    for entity_id in trackers:
        if (tracked := hass.states.get(entity_id)) is not None:
            times.append(tracked.last_reported)
        entry = ent_reg.async_get(entity_id)
        if entry is None or entry.device_id is None:
            continue
        for other in er.async_entries_for_device(ent_reg, entry.device_id):
            if (other_state := hass.states.get(other.entity_id)) is not None:
                times.append(other_state.last_reported)
    return max(times)


def phone_trackers(hass: HomeAssistant, entity_id: str) -> list[str]:
    """The Companion app trackers behind a source: a person's active one, the source itself, or its phone's."""
    ent_reg = er.async_get(hass)
    state = hass.states.get(entity_id)
    active = state.attributes.get("source") if state is not None else None
    if isinstance(active, str):
        candidates = [ent_reg.async_get(active)]
    else:
        entry = ent_reg.async_get(entity_id)
        if entry is None:
            return []
        candidates = [entry]
        if entry.domain != "device_tracker" and entry.device_id is not None:
            candidates = er.async_entries_for_device(ent_reg, entry.device_id)
    return [e.entity_id for e in candidates if e and e.domain == "device_tracker" and e.platform == "mobile_app"]


def in_flight(hass: HomeAssistant, entity_id: str) -> bool:
    """Whether the source's phone is on a plane, by the speed or altitude its tracker reports.

    Only the Companion app is believed: it always gives metres per second and metres. Other trackers use km/h, knots
    or feet, and a car on a motorway must not look like a plane.
    """

    def over(state: State, key: str, limit: float) -> bool:
        value = state.attributes.get(key)
        return isinstance(value, (int, float)) and value >= limit

    return any(
        over(state, "speed", FLIGHT_SPEED_MS) or over(state, "altitude", FLIGHT_ALTITUDE_M)
        for tracker in phone_trackers(hass, entity_id)
        if (state := hass.states.get(tracker)) is not None
    )


def read_location(hass: HomeAssistant, state: State | None) -> tuple[str | None, str | None, str] | None:
    """(country, tz, how) for the current state of a source entity, or None if unknown.

    Blocking (geocoding); call from an executor.
    """
    if state is None:
        return None
    code = _attr(state, ATTR_COUNTRY_KEYS)
    if isinstance(code, str) and len(code.strip()) == 2 and code.strip().isalpha():
        country = code.strip().upper()
        tz = _attr(state, ATTR_TZ_KEYS)
        if not _valid_zone(tz):  # Android sends the literal string "null" for missing values
            tz = None
        lat = state.attributes.get(ATTR_LATITUDE)
        lon = state.attributes.get(ATTR_LONGITUDE)
        return country, tz if isinstance(tz, str) else geo.timezone_for(country, lat, lon), "geocoded_sensor"
    lat = state.attributes.get(ATTR_LATITUDE)
    lon = state.attributes.get(ATTR_LONGITUDE)
    acc = state.attributes.get("gps_accuracy")
    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
        if isinstance(acc, (int, float)) and acc > MAX_GPS_ACCURACY_M:
            return None
        country = geo.country_at(float(lat), float(lon))
        return country, geo.timezone_for(country, float(lat), float(lon)), "gps"
    if state.state == STATE_HOME:
        country = geo.country_at(hass.config.latitude, hass.config.longitude)
        return country, hass.config.time_zone, "home_zone"
    return None


class ResidencyCoordinator(DataUpdateCoordinator[PersonData]):
    """Samples one person's location and evaluates the selected rules."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, store: Store, rules: dict[str, Rule]) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_PERSON]}",
            update_interval=timedelta(minutes=SAMPLE_INTERVAL_MINUTES),
        )
        self.store = store
        self.all_rules = rules
        self.person: str = entry.data[CONF_PERSON]
        self._unsub_state: Any = None
        self._unsub_settle: Any = None
        self._last_change_check: datetime | None = None
        self.source_stale = False
        self.last_heard: datetime | None = None
        self.pick_rule: str | None = None
        self.pick_year: int | None = None

    # -- configuration ------------------------------------------------------

    @property
    def source_entity(self) -> str:
        if CONF_SOURCE in self.config_entry.options:
            return self.config_entry.options[CONF_SOURCE] or self.person
        return self.config_entry.data.get(CONF_SOURCE) or self.person

    @property
    def rule_ids(self) -> list[str]:
        ids = self.config_entry.options.get(CONF_RULES, self.config_entry.data.get(CONF_RULES, []))
        return [r for r in ids if r in self.all_rules]

    @property
    def rules(self) -> list[Rule]:
        return [self.all_rules[r] for r in self.rule_ids]

    @property
    def citizenships(self) -> list[str]:
        return list(self.config_entry.options.get(CONF_CITIZENSHIPS, []))

    @property
    def tax_countries(self) -> list[str]:
        return list(self.config_entry.options.get(CONF_TAX_COUNTRIES, []))

    @property
    def suggest_days(self) -> int:
        return int(self.config_entry.options.get(CONF_SUGGEST_DAYS, DEFAULT_SUGGEST_DAYS))

    @property
    def facts(self) -> dict[str, Any]:
        derived = derive_facts(self.citizenships, self.tax_countries)
        return merge_facts(derived, dict(self.config_entry.options.get(CONF_FACTS, {})))

    @property
    def facts_by_year(self) -> dict[int, dict[str, Any]]:
        return {int(y): dict(v) for y, v in self.config_entry.options.get(CONF_FACTS_BY_YEAR, {}).items()}

    @property
    def gap_hours(self) -> float:
        return float(self.config_entry.options.get(CONF_GAP_HOURS, DEFAULT_GAP_HOURS))

    @property
    def person_name(self) -> str:
        state = self.hass.states.get(self.person)
        if state and state.name:
            return state.name
        return self.person.split(".", 1)[-1].replace("_", " ").title()

    # -- lifecycle ----------------------------------------------------------

    @callback
    def async_start(self) -> None:
        self._unsub_state = async_track_state_change_event(self.hass, [self.source_entity], self._async_source_changed)

    @callback
    def async_stop(self) -> None:
        if self._unsub_state:
            self._unsub_state()
            self._unsub_state = None
        if self._unsub_settle:
            self._unsub_settle()
            self._unsub_settle = None

    async def _async_source_changed(self, event: Event[EventStateChangedData]) -> None:
        # GPS can update every few seconds; a country can't change that fast.
        now = dt_util.utcnow()
        if self._last_change_check and now - self._last_change_check < timedelta(seconds=CHANGE_CHECK_SECONDS):
            return
        self._last_change_check = now
        if self.source_entity.startswith("sensor.") and phone_trackers(self.hass, self.source_entity):
            if self._unsub_settle is None:
                self._unsub_settle = async_call_later(self.hass, TRACKER_SETTLE_SECONDS, self._async_settled)
            return
        await self._async_sample_change()

    async def _async_settled(self, _now: datetime) -> None:
        self._unsub_settle = None
        await self._async_sample_change()

    async def _async_sample_change(self) -> None:
        if await self.async_sample(only_if_changed=True):
            await self.async_request_refresh()

    # -- sampling -----------------------------------------------------------

    def _sample_blocking(self, state: State | None, now: datetime, only_if_changed: bool) -> bool:
        loc = read_location(self.hass, state)
        if loc is None:
            return False
        country, tz, how = loc
        last = self.store.last_observation(self.person)
        if last is not None:
            ob, _ = last
            recent = now - ob.ts < timedelta(minutes=MIN_RECORD_SPACING_MINUTES)
            if ob.country == country and (recent or only_if_changed):
                return False
        self.store.add_observation(self.person, Observation(now, country, tz), how)
        return last is None or last[0].country != country

    async def async_sample(self, only_if_changed: bool = False) -> bool:
        """Record the current location. Returns True if the country changed."""
        state = self.hass.states.get(self.source_entity)
        now = dt_util.utcnow()
        self.last_heard = last_heard(self.hass, state)
        limit = STALE_HOME_HOURS if state is not None and state.state == STATE_HOME else STALE_AWAY_HOURS
        self.source_stale = self.last_heard is not None and now - self.last_heard > timedelta(hours=limit)
        if self.source_stale:
            # A phone abroad with no data keeps showing the last country it reported. Don't record it again.
            return False
        if in_flight(self.hass, self.source_entity):
            # Flying over a country isn't time in it. The gap this leaves is time in transit, as in flight mode.
            return False
        return await self.hass.async_add_executor_job(self._sample_blocking, state, now, only_if_changed)

    # -- evaluation ---------------------------------------------------------

    def build(self, now: datetime) -> tuple[dict[date, DayRecord], date, date | None, Observation | None, str | None]:
        """Blocking: load everything for this person and build day records."""
        obs = self.store.observations(self.person)
        manual = self.store.manual_days(self.person)
        excl = self.store.exclusions(self.person)
        default_tz = ZoneInfo(self.hass.config.time_zone)
        days = build_days(obs, now, manual, excl, max_gap=timedelta(hours=MAX_GAP_HOURS), default_tz=default_tz)
        last = obs[-1] if obs else None
        local_tz = default_tz
        if last and last.tz:
            try:
                local_tz = ZoneInfo(last.tz)
            except (ValueError, KeyError):
                local_tz = default_tz
        today = now.astimezone(local_tz).date()
        starts = [o.ts.astimezone(local_tz).date() for o in obs[:1]] + [m.day for m in manual]
        tracking_start = min(starts) if starts else None
        last_source = self.store.last_observation(self.person)
        return days, today, tracking_start, last, last_source[1] if last_source else None

    def _evaluate_blocking(self, now: datetime) -> PersonData:
        days, today, tracking_start, last, source = self.build(now)
        evaluator = Evaluator(days, today, self.facts, tracking_start, self.facts_by_year)
        results = {rule.id: evaluator.evaluate(rule) for rule in self.rules}
        picked = self._pick_blocking(days, today, tracking_start, evaluator)
        country_since = None
        if last is not None:
            for ob in reversed(self.store.observations(self.person, now - timedelta(days=400))):
                if ob.country != last.country:
                    break
                country_since = ob.ts
        gap = last is None or (now - last.ts) > timedelta(hours=self.gap_hours) or self.source_stale
        country_days: dict[str, int] = {}
        for d, rec in days.items():
            if d.year == today.year and d <= today:
                for c in rec.any_part:
                    if c not in rec.excluded:
                        country_days[c] = country_days.get(c, 0) + 1
        return PersonData(
            country=last.country if last else None,
            country_since=country_since,
            last_seen=last.ts if last else None,
            source=source,
            gap=gap,
            today=today,
            source_stale=self.source_stale,
            last_heard=self.last_heard,
            **picked,
            results=results,
            tracking_start=tracking_start,
            country_days=dict(sorted(country_days.items(), key=lambda kv: (-kv[1], kv[0]))),
        )

    @property
    def pickable_rules(self) -> list[Rule]:
        """Jurisdictions the look-back picker offers: tax-period rules, not rolling stay limits."""
        return [r for r in self.rules if r.kind != "stay_limit"]

    def _pick_blocking(
        self, days: dict[date, DayRecord], today: date, tracking_start: date | None, evaluator: Evaluator
    ) -> dict[str, Any]:
        rules = {r.id: r for r in self.pickable_rules}
        if not rules:
            return {}
        rule = rules.get(self.pick_rule or "") or next(iter(rules.values()))
        spec = rule.version_for(today).period
        current = spec.containing(today).start.year
        first = min((tracking_start or today).year, current)
        years = list(range(current, first - 1, -1))
        year = self.pick_year if self.pick_year in years else current
        on = spec.containing(date(year, spec.start_month, spec.start_day)).start if year < current else today
        res = evaluator.evaluate(rule, on)
        country_days: dict[str, int] = {}
        d = res.period_start
        while d <= min(res.period_end, today):
            rec = days.get(d)
            for c in rec.any_part if rec else ():
                if c not in rec.excluded:
                    country_days[c] = country_days.get(c, 0) + 1
            d += timedelta(days=1)
        return {
            "years": years,
            "picked_rule": rule.id,
            "picked_year": year,
            "picked": res,
            "picked_country_days": dict(sorted(country_days.items(), key=lambda kv: (-kv[1], kv[0]))),
        }

    async def async_pick(self, rule_id: str | None = None, year: int | None = None) -> None:
        """Change the look-back selection and recompute, without taking a new location sample."""
        if rule_id is not None:
            self.pick_rule = rule_id
        if year is not None:
            self.pick_year = year
        data = await self.hass.async_add_executor_job(self._evaluate_blocking, dt_util.utcnow())
        self.async_set_updated_data(data)

    async def _async_update_data(self) -> PersonData:
        await self.async_sample()
        now = dt_util.utcnow()
        data = await self.hass.async_add_executor_job(self._evaluate_blocking, now)
        self._update_issue(data)
        return data

    @callback
    def _update_issue(self, data: PersonData) -> None:
        issue_id = f"location_gap_{self.config_entry.entry_id}"
        if data.gap:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="location_gap",
                translation_placeholders={
                    "person": self.person_name,
                    "hours": str(int(self.gap_hours)),
                    "source": self.source_entity,
                    "last_heard": dt_util.as_local(data.last_heard).strftime("%Y-%m-%d %H:%M")
                    if data.last_heard
                    else "never",
                },
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
        self._update_suggestions(data)

    @callback
    def _update_suggestions(self, data: PersonData) -> None:
        """Offer rules for countries where this person is spending real time."""
        entry_id = self.config_entry.entry_id
        enabled = set(self.rule_ids)
        wanted: set[str] = set()
        if self.suggest_days > 0:
            for country, n in data.country_days.items():
                if n < self.suggest_days:
                    continue
                for rule in rules_for_country(self.all_rules, country):
                    if rule.id in enabled:
                        continue
                    wanted.add(rule.id)
                    ir.async_create_issue(
                        self.hass,
                        DOMAIN,
                        f"suggest_{entry_id}_{rule.id}",
                        is_fixable=True,
                        is_persistent=False,
                        severity=ir.IssueSeverity.WARNING,
                        translation_key="suggest_rule",
                        translation_placeholders={
                            "person": self.person_name,
                            "jurisdiction": rule.name,
                            "days": str(n),
                            "year": str(data.today.year),
                        },
                        data={"entry_id": entry_id, "rule_id": rule.id},
                    )
        for rule_id in self.all_rules:
            if rule_id not in wanted:
                ir.async_delete_issue(self.hass, DOMAIN, f"suggest_{entry_id}_{rule_id}")

    def days_for_export(self, start: date, end: date) -> list[dict[str, Any]]:
        """Blocking: one row per date for the export action."""
        days, _, _, _, _ = self.build(dt_util.utcnow())
        rows = []
        d = start
        while d <= end:
            rec = days.get(d)
            rows.append(
                {
                    "date": d.isoformat(),
                    "countries": sorted(rec.any_part) if rec else [],
                    "midnight": rec.midnight if rec else None,
                    "full_day": rec.full_day if rec else None,
                    "complete": rec.complete if rec else False,
                    "manual": rec.manual if rec else False,
                    "excluded": dict(rec.excluded) if rec else {},
                }
            )
            d += timedelta(days=1)
        return rows
