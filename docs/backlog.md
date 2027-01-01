# Backlog

Things worth doing later that nobody has started. This file is public, so security problems never go here: see [SECURITY.md](../SECURITY.md).

When one is done, delete it in the same pull request and record any change in behaviour in [decisions.md](decisions.md).

| | What | Added | When |
|---|---|---|---|
| 1 | [A restart makes a silent phone look as if it has just reported](#1-a-restart-makes-a-silent-phone-look-as-if-it-has-just-reported) | 1 January 2027 | Not decided, not urgent |

## 1. A restart makes a silent phone look as if it has just reported

**Why:** it can add a day in the wrong country. Residency Days stops recording once the phone has been silent for 12 hours (24 at home), judged by `last_reported` on the source, its tracker and the other entities on the phone (`last_heard` in `coordinator.py`, decision D25). When Home Assistant restarts, restored entities appear to get a new `last_reported`, so the silence is counted from the restart.

If the phone is off or has no data at that moment, its last known country can go on being recorded for up to 12 more hours (24 at home), and the gap sensor turns on later than it should. It matters around a border crossing or a flight. Until it is fixed, correct such a day by hand: see [adding-days.md](adding-days.md).

Found on 1 January 2027 in 0.1.4, from the times a live system showed after a restart and by reading the code. Not yet reproduced in a test.

To do:
- [ ] A test that restarts Home Assistant while the phone is silent.
- [ ] Stop counting a restored state as a report from the phone.
