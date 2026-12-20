# Jurisdictions

Generated from the files in `custom_components/residency_days/rules/` by `scripts/build_docs.py`.
Do not edit by hand.

| Id | Jurisdiction | Type | Counts | Period | Test |
|---|---|---|---|---|---|
| `au` | Australia | day test | any part of a day | from 1 Jul | 183-day test - 183 days or more in the income year (1 July to 30 June), unless your usual place of abode is outside Australia. |
| `at` | Austria | indicative | any part of a day | calendar year | Habitual abode - resident in any event after a stay of more than six months. |
| `be` | Belgium | indicative | any part of a day | calendar year | No day test. Residence follows your domicile, your centre of economic interests or registration in a commune's population register. |
| `ca` | Canada | day test | any part of a day | calendar year | Sojourner rule - staying 183 days or more in a calendar year makes you a deemed resident for the whole year. |
| `cn` | China (mainland) | day test | full 24 hours only | calendar year | 183 days or more in the calendar year, where only days with a full 24 hours in mainland China count. |
| `dk` | Denmark | indicative | any part of a day | calendar year | A stay of at least six consecutive months makes you fully tax liable from the first day; short holiday trips abroad count towards it. |
| `fr` | France | indicative | any part of a day | calendar year | No fixed day test. Residence depends on your home or principal place of stay, your main professional activity, or your centre of economic interests. |
| `de` | Germany | indicative | any part of a day | calendar year | Habitual abode - a continuous stay of more than six months (it can span the year-end); short interruptions do not break it. |
| `in` | India | day test | any part of a day | from 1 Apr | 182 days in the tax year (1 April to 31 March), or 60 days plus 365 days over the four previous years (120 days for visiting citizens and persons of Indian origin with Indian income over INR 15 lakh). |
| `ie` | Ireland | day test | any part of a day | calendar year | Resident with 183 days in the tax year, or 280 days over this year and last (years with 30 days or fewer are ignored). |
| `it` | Italy | day test | any fraction of a day | calendar year | Physical presence for most of the calendar year (183 days, 184 in a leap year), counting fractions of days. |
| `nl` | Netherlands | indicative | any part of a day | calendar year | No day test. Residence is judged on all the facts and circumstances. |
| `nz` | New Zealand | day test | any part of a day | from 1 Apr | More than 183 days in any 12-month period (part days count as whole days). |
| `no` | Norway | day test | any part of a day | calendar year | More than 183 days in any 12-month period, or more than 270 days in any 36-month period. |
| `pl` | Poland | day test | any part of a day | calendar year | More than 183 days in Poland in the tax year (calendar year). |
| `pt` | Portugal | day test | any part of a day | calendar year | More than 183 days, consecutive or not, in any 12-month period that starts or ends in the tax year. |
| `sg` | Singapore | day test | any part of a day | calendar year | 183 days or more physically present (or employed) in Singapore in the calendar year before the year of assessment. |
| `za` | South Africa | day test | any part of a day | from 1 Mar | Physical presence test - more than 91 days this tax year and in each of the five previous years, and more than 915 days in total over those five years. |
| `es` | Spain | day test | any part of a day | calendar year | More than 183 days in Spain in the calendar year. |
| `se` | Sweden | indicative | any part of a day | calendar year | A continuous stay of at least six months (temporary absences included) can make you resident on its own. |
| `ch` | Switzerland | indicative | any part of a day | calendar year | A stay of at least 30 consecutive days with gainful activity, or 90 consecutive days without; short absences ignored. |
| `th` | Thailand | day test | any part of a day | calendar year | 180 days or more in Thailand in the calendar year, added up across stays. |
| `ae` | United Arab Emirates | day test | any part of a day | calendar year | 183 days in a consecutive 12-month period, or 90 days if you are a UAE or GCC national or residence-permit holder with a permanent home or job in the UAE. |
| `gb` | United Kingdom | day test | present at midnight | from 6 Apr | Statutory Residence Test - days are counted at midnight; 183+ days is automatically UK resident, fewer than 16 (or 46) automatically not, in between it depends on your UK ties. |
| `us` | United States | day test | any part of a day | calendar year | Substantial presence test - at least 31 days this year and 183 weighted days over three years (this year x1, last year x1/3, the year before x1/6). |
| `schengen` | Schengen area (90/180) | stay limit | any part of a day | rolling 180 days | Short stays in the Schengen area are limited to 90 days in any 180-day period. Applies to non-EU/EEA/Swiss citizens without a Schengen residence permit or long-stay visa. |

## Details

### Australia (`au`)

183-day test - 183 days or more in the income year (1 July to 30 June), unless your usual place of abode is outside Australia.

Notes:

- All days physically present count, including the days of arrival and departure.
- Meeting 183 days does not make you resident if your usual place of abode is outside Australia and you do not intend to live there. The primary "resides" test is not day-based.
- The government has announced new day-based residency rules (183-day primary test plus 45-day secondary tests) that are not yet law. This file will get a new version when they are.

Sources:

- <https://www.ato.gov.au/individuals-and-families/coming-to-australia-or-going-overseas/residency-tests/residency-the-183-day-test>
- <https://taxsummaries.pwc.com/australia/individual/residence>

### Austria (`at`)

Habitual abode - resident in any event after a stay of more than six months.

Notes:

- Short absences do not break the stay, but the law does not define "short". This integration treats gaps of up to 14 days as short. That is an assumption, not law.
- Having an abode (Wohnsitz) in Austria makes you resident regardless of days and is not assessed.

Sources:

- <https://taxsummaries.pwc.com/austria/individual/residence>

### Belgium (`be`)

No day test. Residence follows your domicile, your centre of economic interests or registration in a commune's population register.

Notes:

- The days shown are for your records only.

Sources:

- <https://taxsummaries.pwc.com/belgium/individual/residence>

### Canada (`ca`)

Sojourner rule - staying 183 days or more in a calendar year makes you a deemed resident for the whole year.

Notes:

- Each day or part of a day in Canada counts.
- Days commuting from the United States to work in Canada do not count; exclude them with the residency_days.exclude_days action.
- Factual residence (significant residential ties) is not day-based and is not assessed.

Sources:

- <https://www.canada.ca/en/revenue-agency/services/tax/international-non-residents/individuals-leaving-entering-canada-non-residents/deemed-residents.html>
- <https://laws-lois.justice.gc.ca/eng/acts/I-3.3/section-250.html>

### China (mainland) (`cn`)

183 days or more in the calendar year, where only days with a full 24 hours in mainland China count.

Notes:

- A day counts only if you were in mainland China for the whole 24 hours, so arrival and departure days drop out. Hong Kong, Macau and Taiwan are separate.
- The six-year rule for worldwide income (reset by a single trip abroad of more than 30 days) is not assessed.

Sources:

- <https://fgk.chinatax.gov.cn/eng/c102962/c102967/c102997/c103004/c5248304/content.html>
- <https://taxsummaries.pwc.com/Peoples-Republic-of-China/Individual/Residence>

### Denmark (`dk`)

A stay of at least six consecutive months makes you fully tax liable from the first day; short holiday trips abroad count towards it.

Notes:

- Short absences do not break the stay, but the law does not define "short". This integration treats gaps of up to 14 days as short. That is an assumption, not law.
- Stays abroad for work may interrupt the six months; only holiday-length gaps are bridged here.
- Having a residence available in Denmark is a separate test and is not assessed.

Sources:

- <https://taxsummaries.pwc.com/denmark/individual/residence>

### France (`fr`)

No fixed day test. Residence depends on your home or principal place of stay, your main professional activity, or your centre of economic interests.

Notes:

- The days shown are for your records. More than 183 days is commonly treated as making France your principal place of stay, so 183 is shown as a reference, not a legal threshold.
- Overseas departments (Guadeloupe, Martinique, French Guiana, Reunion, Mayotte) are counted as France.

Sources:

- <https://taxsummaries.pwc.com/france/individual/residence>

### Germany (`de`)

Habitual abode - a continuous stay of more than six months (it can span the year-end); short interruptions do not break it.

Notes:

- Short absences do not break the stay, but the law does not define "short". This integration treats gaps of up to 14 days as short. That is an assumption, not law.
- A residence (Wohnsitz) you keep available in Germany makes you resident regardless of days and is not assessed.

Sources:

- <https://taxsummaries.pwc.com/germany/individual/residence>

### India (`in`)

182 days in the tax year (1 April to 31 March), or 60 days plus 365 days over the four previous years (120 days for visiting citizens and persons of Indian origin with Indian income over INR 15 lakh).

Facts you can set in the options:

- `in_visiting_citizen_or_pio`: Are you an Indian citizen or person of Indian origin visiting India (or a citizen who left India for employment abroad)?
- `in_visiting_high_income`: Are you a visiting citizen or person of Indian origin with Indian income over INR 15 lakh?

Notes:

- Partial-day treatment is not spelled out in the cited source; a day counts if you were there at any time that day (the stricter reading).
- Meeting the 120-day rule makes you "resident but not ordinarily resident". The deemed-resident rule for citizens not taxed elsewhere is not day-based and is not assessed.

Sources:

- <https://www.incometaxindia.gov.in/w/residential-status-in-india/residence-in-india-for-the-purpose-of-the-income-tax-act>
- <https://taxsummaries.pwc.com/india/individual/residence>

### Ireland (`ie`)

Resident with 183 days in the tax year, or 280 days over this year and last (years with 30 days or fewer are ignored).

Notes:

- Since 2009 you are present for a day if you are in Ireland at any time during it; up to 2008 only midnight presence counted.
- Airside transit and force majeure days can be excluded with the residency_days.exclude_days action.

Sources:

- <https://www.revenue.ie/en/jobs-and-pensions/tax-residence/resident-for-tax-purposes.aspx>
- <https://www.irishstatutebook.ie/1997/en/act/pub/0039/sec0819.html>

### Italy (`it`)

Physical presence for most of the calendar year (183 days, 184 in a leap year), counting fractions of days.

Notes:

- From 2024 presence in Italy for even a fraction of a day counts as a whole day.
- Registration in the resident population registry, domicile and habitual residence are separate criteria and are not assessed.
- Before 2024 physical presence was not a test on its own; earlier years are shown with the 2024 rule for reference only.
- Merely incidental presence, such as an airport transfer, can be excluded with the residency_days.exclude_days action.

Sources:

- <https://taxsummaries.pwc.com/italy/individual/residence>
- <https://agenziaentrate.gov.it/portale/documents/20143/6519685/Circolare_20_del_4_11_2024_Eng.pdf/bdacb2e0-a699-5180-719e-665210459d75>

### Netherlands (`nl`)

No day test. Residence is judged on all the facts and circumstances.

Notes:

- The days shown are for your records only. As a guide, expatriates who stay more than a year are generally treated as resident.

Sources:

- <https://taxsummaries.pwc.com/netherlands/individual/residence>

### New Zealand (`nz`)

More than 183 days in any 12-month period (part days count as whole days).

Notes:

- Parts of days, such as the day you arrive and leave, count as whole days.
- The tax year runs from 1 April to 31 March; 12-month windows that start or end in it are checked (approximated as 365 days).
- Non-resident visitors are exempt from the 183-day rule. The permanent place of abode test and the 325-day absence rule are not assessed.

Sources:

- <https://www.ird.govt.nz/international/residency/tax-residency/tax-residency-rules>
- <https://taxsummaries.pwc.com/new-zealand/individual/residence>

### Norway (`no`)

More than 183 days in any 12-month period, or more than 270 days in any 36-month period.

Notes:

- All whole or partial days in Norway count.
- The 12-month window is approximated as 365 days and the 36-month window as 1,095 days. Windows that start or end in the calendar year are checked.
- Ending Norwegian residence after moving away has separate rules (61 days, no dwelling) that are not assessed.

Sources:

- <https://www.skatteetaten.no/en/person/taxes/get-the-taxes-right/abroad/tax-when-you-move-to-norway>
- <https://taxsummaries.pwc.com/norway/individual/residence>

### Poland (`pl`)

More than 183 days in Poland in the tax year (calendar year).

Notes:

- Partial-day treatment is not spelled out in the cited source; a day counts if you were there at any time that day (the stricter reading).
- Centre of vital interests in Poland is a separate test and is not assessed.

Sources:

- <https://taxsummaries.pwc.com/poland/individual/residence>

### Portugal (`pt`)

More than 183 days, consecutive or not, in any 12-month period that starts or ends in the tax year.

Notes:

- Partial-day treatment is not spelled out in the cited source; a day counts if you were there at any time that day (the stricter reading).
- The 12-month window is approximated as 365 days.
- Keeping a habitual residence in Portugal is a separate test and is not assessed.

Sources:

- <https://taxsummaries.pwc.com/portugal/individual/residence>

### Schengen area (90/180) (`schengen`)

Short stays in the Schengen area are limited to 90 days in any 180-day period. Applies to non-EU/EEA/Swiss citizens without a Schengen residence permit or long-stay visa.

Facts you can set in the options:

- `schengen_90_180_applies`: Does the 90/180-day limit apply to you (you are not an EU/EEA/Swiss citizen and have no Schengen residence permit or long-stay visa)?

Notes:

- The day you enter and the day you leave both count.
- Monaco, San Marino and Vatican City are not members but have open borders with the area, so days there are counted as inside it.
- Cyprus and Ireland are not in the Schengen area. Cyprus is expected to join; this file will get a new member entry when it does.
- Days spent under a national long-stay visa or residence permit of a Schengen state do not count; exclude them with the residency_days.exclude_days action.

Sources:

- <https://home-affairs.ec.europa.eu/policies/schengen/schengen-area_en>
- <https://home-affairs.ec.europa.eu/policies/schengen-borders-and-visa/border-crossing_en>

### Singapore (`sg`)

183 days or more physically present (or employed) in Singapore in the calendar year before the year of assessment.

Notes:

- Presence for any part of a day counts as a day.
- The 2-year and 3-year administrative concessions for foreign employees are not assessed.
- Days of employment in Singapore (including temporary absences) can also count; only physical presence is tracked here.

Sources:

- <https://www.iras.gov.sg/taxes/individual-income-tax/basics-of-individual-income-tax/tax-residency-and-tax-rates/working-out-my-tax-residency>
- <https://taxsummaries.pwc.com/singapore/individual/residence>

### South Africa (`za`)

Physical presence test - more than 91 days this tax year and in each of the five previous years, and more than 915 days in total over those five years.

Notes:

- The tax year runs from 1 March to the end of February. A part day counts as a full day.
- The physical presence test only applies if you are not ordinarily resident in South Africa (that test is not day-based).
- You stop being resident under this test after 330 continuous full days outside South Africa; that is not assessed.

Sources:

- <https://www.sars.gov.za/individuals/tax-during-all-life-stages-and-events/tax-and-non-residents/>
- <https://www.sars.gov.za/wp-content/uploads/Legal/Notes/LAPD-IntR-IN-2012-04-Resident-definition-natural-person-physical-presence.pdf>

### Spain (`es`)

More than 183 days in Spain in the calendar year.

Notes:

- Partial-day treatment is not spelled out in the cited source; a day counts if you were there at any time that day (the stricter reading).
- Sporadic absences count as days in Spain unless you can prove tax residence elsewhere; this integration only counts days actually spent in Spain.
- Centre of economic interests and family-presumption tests are not assessed.

Sources:

- <https://taxsummaries.pwc.com/spain/individual/residence>

### Sweden (`se`)

A continuous stay of at least six months (temporary absences included) can make you resident on its own.

Notes:

- Short absences do not break the stay, but the law does not define "short". This integration treats gaps of up to 14 days as short. That is an assumption, not law.
- A proposed rule (160 days in a calendar year, counting only overnight stays) is not in force and is not used.
- Living in Sweden or having an essential connection to Sweden are separate tests and are not assessed.

Sources:

- <https://taxsummaries.pwc.com/sweden/individual/residence>

### Switzerland (`ch`)

A stay of at least 30 consecutive days with gainful activity, or 90 consecutive days without; short absences ignored.

Facts you can set in the options:

- `ch_gainful_activity`: Do you work (or intend to work) in Switzerland during the stay?

Notes:

- Short absences do not break the stay, but the law does not define "short". This integration treats gaps of up to 14 days as short. That is an assumption, not law.
- The intention to stay and the purpose of the stay matter; the day count is only part of the test.

Sources:

- <https://taxsummaries.pwc.com/switzerland/individual/residence>

### Thailand (`th`)

180 days or more in Thailand in the calendar year, added up across stays.

Notes:

- Partial-day treatment is not spelled out in the cited source; a day counts if you were there at any time that day (the stricter reading).

Sources:

- <https://taxsummaries.pwc.com/thailand/individual/residence>

### United Arab Emirates (`ae`)

183 days in a consecutive 12-month period, or 90 days if you are a UAE or GCC national or residence-permit holder with a permanent home or job in the UAE.

Facts you can set in the options:

- `ae_90_day_conditions`: Are you a UAE/GCC national or UAE residence-permit holder with a permanent place of residence or employment in the UAE?

Notes:

- Part days count. The UAE has no personal income tax; residency matters mainly for a Tax Residency Certificate under tax treaties.
- The 12-month window is approximated as 365 days.

Sources:

- <https://taxsummaries.pwc.com/United-Arab-Emirates/Individual/Residence>
- <https://uaelegislation.gov.ae/en/legislations/1574/download>

### United Kingdom (`gb`)

Statutory Residence Test - days are counted at midnight; 183+ days is automatically UK resident, fewer than 16 (or 46) automatically not, in between it depends on your UK ties.

Facts you can set in the options:

- `uk_resident_prior_3_years`: Were you UK resident in any of the previous three tax years?
- `uk_ties`: How many UK ties do you have this tax year (family, accommodation, work, 90-day, country)? 0 to 5

Notes:

- The tax year runs from 6 April to 5 April.
- A day counts if you are in the UK at the end of it (midnight). Transit days and up to 60 days of exceptional circumstances can be excluded with the residency_days.exclude_days action.
- The deeming rule is applied automatically when you were UK resident in one of the last three years and have 3 or more ties - days present but not at midnight above 30 are added.
- The only-home and full-time-work tests are not assessed; check them yourself.

Sources:

- <https://www.gov.uk/government/publications/rdr3-statutory-residence-test-srt>
- <https://taxsummaries.pwc.com/united-kingdom/individual/residence>

### United States (`us`)

Substantial presence test - at least 31 days this year and 183 weighted days over three years (this year x1, last year x1/3, the year before x1/6).

Notes:

- Any part of a day in the US counts as a day.
- US citizens and green card holders are US tax residents whatever their day count.
- Days that do not count (commuting from Canada or Mexico, transit of under 24 hours, a medical condition that arose in the US, exempt students, teachers and diplomats) can be excluded with the residency_days.exclude_days action.
- The closer connection exception can still apply below 183 days in the current year (IRS Form 8840).

Sources:

- <https://www.irs.gov/individuals/international-taxpayers/substantial-presence-test>
- <https://taxsummaries.pwc.com/united-states/individual/residence>
