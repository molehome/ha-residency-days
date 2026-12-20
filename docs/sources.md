# Sources

Generated from the rule files by `scripts/build_docs.py`. Do not edit by hand.

## How rules are checked

Every jurisdiction is a YAML file in `custom_components/residency_days/rules/`. Each one lists the sources it
was written from and records two things about how it was checked:

- **verification**
  - `official`: checked against the tax authority's own guidance, the law itself, or the authority's own
    submission to the OECD's tax residency pages.
  - `secondary`: checked against a reputable adviser summary, usually PwC Worldwide Tax Summaries. Treat
    these as a good starting point and confirm with an official source or adviser before relying on them.
- **last_reviewed**: the date someone last re-checked the rule against its sources.

Where a source is silent on a detail (most often how a part day counts), the rule takes the stricter
reading and says so in its notes. Assumptions made for any other reason are also written in the notes.

A scheduled CI job (`Rule review`, monthly) fails when any rule has not been reviewed for 365 days, so
stale rules are visible. When a law changes, a new dated version is added to the rule file so earlier
years keep being counted by the rule that applied then.

## Summary

- Rules: 98 (97 countries and the Schengen 90/180 limit)
- Checked against official sources: 29
- Checked against secondary sources: 69
- Review dates: 2026-12-20 to 2026-12-20

## Map and time zone data

- Country boundaries: [Natural Earth](https://www.naturalearthdata.com/) 1:50m admin-0 countries, with
  1:10m shapes for territories too small for 1:50m (Gibraltar). Public domain.
- Time zones: IANA tz database `zone.tab`. Public domain.
- Both are bundled and built by `scripts/build_geodata.py`; no lookups leave Home Assistant.

## Sources by jurisdiction

| Jurisdiction | Verification | Reviewed | Sources |
|---|---|---|---|
| Albania (`al`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/albania/individual/residence) |
| Argentina (`ar`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/argentina/individual/residence) |
| Armenia (`am`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/armenia/individual/residence) |
| Australia (`au`) | official | 2026-12-20 | [ato.gov.au](https://www.ato.gov.au/individuals-and-families/coming-to-australia-or-going-overseas/residency-tests/residency-the-183-day-test)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/australia/individual/residence)<br>[ato.gov.au](https://www.ato.gov.au/individuals-and-families/coming-to-australia-or-going-overseas/coming-to-australia/tax-free-threshold-for-newcomers-to-australia)<br>[ato.gov.au](https://www.ato.gov.au/individuals-and-families/coming-to-australia-or-going-overseas/living-overseas-and-becoming-a-foreign-tax-resident) |
| Austria (`at`) | official | 2026-12-20 | [jusline.at](https://www.jusline.at/gesetz/bao/paragraf/26.pdf)<br>[findok.bmf.gv.at](https://findok.bmf.gv.at/findok/resources/pdf/ebbaba33-c1c0-493e-840b-15de1959b13c/106978.pdf)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/austria/individual/residence) |
| Azerbaijan (`az`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/azerbaijan/individual/residence) |
| Bangladesh (`bd`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/bangladesh/individual/residence) |
| Belgium (`be`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/belgium/individual/residence) |
| Bosnia and Herzegovina (`ba`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/bosnia-and-herzegovina/individual/residence) |
| Brazil (`br`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/brazil/individual/residence) |
| Bulgaria (`bg`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/bulgaria/individual/residence) |
| Cambodia (`kh`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/cambodia/individual/residence) |
| Canada (`ca`) | official | 2026-12-20 | [canada.ca](https://www.canada.ca/en/revenue-agency/services/tax/international-non-residents/individuals-leaving-entering-canada-non-residents/deemed-residents.html)<br>[laws-lois.justice.gc.ca](https://laws-lois.justice.gc.ca/eng/acts/I-3.3/section-250.html)<br>[canada.ca](https://www.canada.ca/en/revenue-agency/services/tax/international-non-residents/individuals-leaving-entering-canada-non-residents/newcomers-canada-immigrants.html) |
| Chile (`cl`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/chile/individual/residence) |
| China (mainland) (`cn`) | official | 2026-12-20 | [fgk.chinatax.gov.cn](https://fgk.chinatax.gov.cn/eng/c102962/c102967/c102997/c103004/c5248304/content.html)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/Peoples-Republic-of-China/Individual/Residence) |
| Colombia (`co`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/colombia/individual/residence) |
| Costa Rica (`cr`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/costa-rica/individual/residence) |
| Croatia (`hr`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/croatia/individual/residence) |
| Cyprus (`cy`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/cyprus/individual/residence) |
| Czech Republic (`cz`) | official | 2026-12-20 | [financnisprava.gov.cz](https://financnisprava.gov.cz/assets/cs/prilohy/ms-prime-dane/GFR_met_informace_danova_rezidence_2026_FS.pdf)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/czech-republic/individual/residence) |
| Denmark (`dk`) | official | 2026-12-20 | [info.skat.dk](https://info.skat.dk/data.aspx?oid=102253)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/denmark/individual/residence) |
| Dominican Republic (`do`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/dominican-republic/individual/residence) |
| Ecuador (`ec`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/ecuador/individual/residence) |
| Egypt (`eg`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/egypt/individual/residence) |
| Estonia (`ee`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/estonia/individual/residence) |
| Finland (`fi`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/finland/individual/residence) |
| France (`fr`) | official | 2026-12-20 | [oecd.org](https://www.oecd.org/tax/automatic-exchange/crs-implementation-and-assistance/tax-residency/France-Tax-Residency.pdf)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/france/individual/residence)<br>[impots.gouv.fr](https://www.impots.gouv.fr/international-particulier/how-your-income-tax-calculated)<br>[impots.gouv.fr](https://www.impots.gouv.fr/international-en/questions/i-am-moving-or-returning-france-what-income-should-i-declare) |
| Georgia (`ge`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/georgia/individual/residence) |
| Germany (`de`) | official | 2026-12-20 | [gesetze-im-internet.de](https://www.gesetze-im-internet.de/ao_1977/__9.html)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/germany/individual/residence)<br>[expat.hsbc.com](https://www.expat.hsbc.com/expat-explorer/expat-guides/germany/tax-in-germany/) |
| Ghana (`gh`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/ghana/individual/residence) |
| Gibraltar (`gi`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/gibraltar/individual/residence) |
| Greece (`gr`) | official | 2026-12-20 | [aade.gr](https://aade.gr/en/greeks-abroad-non-residents/income-taxation/tax-residence-natural-persons-itc)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/greece/individual/residence) |
| Hong Kong (`hk`) | official | 2026-12-20 | [ird.gov.hk](https://ird.gov.hk/eng/tax/dta_cor.htm)<br>[search.oecd.org](https://search.oecd.org/tax/automatic-exchange/crs-implementation-and-assistance/tax-residency/Hong-Kong-Tax-Residency.pdf)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/hong-kong-sar/individual/residence) |
| Hungary (`hu`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/hungary/individual/residence) |
| Iceland (`is`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/iceland/individual/residence) |
| India (`in`) | official | 2026-12-20 | [incometaxindia.gov.in](https://www.incometaxindia.gov.in/w/residential-status-in-india/residence-in-india-for-the-purpose-of-the-income-tax-act)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/india/individual/residence) |
| Indonesia (`id`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/indonesia/individual/residence) |
| Ireland (`ie`) | official | 2026-12-20 | [revenue.ie](https://www.revenue.ie/en/jobs-and-pensions/tax-residence/resident-for-tax-purposes.aspx)<br>[irishstatutebook.ie](https://www.irishstatutebook.ie/1997/en/act/pub/0039/sec0819.html)<br>[revenue.ie](https://www.revenue.ie/en/life-events-and-personal-circumstances/moving-to-or-from-ireland/moving-or-returning-to-ireland/split-year-treatment-in-your-year-of-arrival.aspx)<br>[revenue.ie](https://www.revenue.ie/en/life-events-and-personal-circumstances/moving-to-or-from-ireland/leaving-ireland/split-year-treatment-in-your-year-of-departure.aspx) |
| Isle of Man (`im`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/isle-of-man/individual/residence) |
| Israel (`il`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/israel/individual/residence) |
| Italy (`it`) | official | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/italy/individual/residence)<br>[agenziaentrate.gov.it](https://agenziaentrate.gov.it/portale/documents/20143/6519685/Circolare_20_del_4_11_2024_Eng.pdf/bdacb2e0-a699-5180-719e-665210459d75) |
| Jamaica (`jm`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/jamaica/individual/residence) |
| Japan (`jp`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/japan/individual/residence) |
| Jersey (`je`) | official | 2026-12-20 | [oecd.org](https://www.oecd.org/tax/automatic-exchange/crs-implementation-and-assistance/tax-residency/Jersey-Residency.pdf)<br>[gov.je](https://www.gov.je/TaxesMoney/IncomeTax/Technical/Guidelines/pages/2022budgettaxsummary.aspx)<br>[gov.je](https://www.gov.je/TaxesMoney/IncomeTax/Individuals/IncomeTaxCircumstances/Pages/ResidencyForJerseyTax.aspx) |
| Jordan (`jo`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/jordan/individual/residence) |
| Kazakhstan (`kz`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/kazakhstan/individual/residence) |
| Kenya (`ke`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/kenya/individual/residence) |
| Latvia (`lv`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/latvia/individual/residence) |
| Liechtenstein (`li`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/liechtenstein/individual/residence) |
| Lithuania (`lt`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/lithuania/individual/residence) |
| Luxembourg (`lu`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/luxembourg/individual/residence) |
| Malaysia (`my`) | official | 2026-12-20 | [hasil.gov.my](https://www.hasil.gov.my/en/individual/individual-life-cycle/income-declaration/non-resident/)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/malaysia/individual/residence) |
| Malta (`mt`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/malta/individual/residence) |
| Mauritius (`mu`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/mauritius/individual/residence) |
| Mexico (`mx`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/mexico/individual/residence) |
| Moldova (`md`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/moldova/individual/residence) |
| Mongolia (`mn`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/mongolia/individual/residence) |
| Montenegro (`me`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/montenegro/individual/residence) |
| Morocco (`ma`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/morocco/individual/residence) |
| Netherlands (`nl`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/netherlands/individual/residence) |
| New Zealand (`nz`) | official | 2026-12-20 | [ird.govt.nz](https://www.ird.govt.nz/international/residency/tax-residency/tax-residency-rules)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/new-zealand/individual/residence) |
| Nigeria (`ng`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/nigeria/individual/residence) |
| North Macedonia (`mk`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/north-macedonia/individual/residence) |
| Norway (`no`) | official | 2026-12-20 | [skatteetaten.no](https://www.skatteetaten.no/en/person/taxes/get-the-taxes-right/abroad/tax-when-you-move-to-norway)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/norway/individual/residence) |
| Pakistan (`pk`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/pakistan/individual/residence) |
| Panama (`pa`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/panama/individual/residence) |
| Paraguay (`py`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/paraguay/individual/residence) |
| Peru (`pe`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/peru/individual/residence) |
| Philippines (`ph`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/philippines/individual/residence) |
| Poland (`pl`) | official | 2026-12-20 | [oecd.org](https://www.oecd.org/tax/automatic-exchange/crs-implementation-and-assistance/tax-residency/Poland-Tax-Residency.pdf)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/poland/individual/residence) |
| Portugal (`pt`) | official | 2026-12-20 | [info.portaldasfinancas.gov.pt](https://info.portaldasfinancas.gov.pt/pt/informacao_fiscal/codigos_tributarios/cirs_rep/pages/irs16.aspx)<br>[info.portaldasfinancas.gov.pt](https://info.portaldasfinancas.gov.pt/pt/apoio_contribuinte/questoes_frequentes/Pages/faqs-00505.aspx)<br>[search.oecd.org](https://search.oecd.org/tax/automatic-exchange/crs-implementation-and-assistance/tax-residency/Portugal-Tax-Residency.pdf) |
| Qatar (`qa`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/qatar/individual/residence) |
| Romania (`ro`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/romania/individual/residence) |
| Saudi Arabia (`sa`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/saudi-arabia/individual/residence) |
| Schengen area (90/180) (`schengen`) | official | 2026-12-20 | [home-affairs.ec.europa.eu](https://home-affairs.ec.europa.eu/policies/schengen/schengen-area_en)<br>[home-affairs.ec.europa.eu](https://home-affairs.ec.europa.eu/policies/schengen-borders-and-visa/border-crossing_en) |
| Serbia (`rs`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/serbia/individual/residence) |
| Singapore (`sg`) | official | 2026-12-20 | [iras.gov.sg](https://www.iras.gov.sg/taxes/individual-income-tax/basics-of-individual-income-tax/tax-residency-and-tax-rates/working-out-my-tax-residency)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/singapore/individual/residence) |
| Slovakia (`sk`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/slovak-republic/individual/residence) |
| Slovenia (`si`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/slovenia/individual/residence) |
| South Africa (`za`) | official | 2026-12-20 | [sars.gov.za](https://www.sars.gov.za/individuals/tax-during-all-life-stages-and-events/tax-and-non-residents/)<br>[sars.gov.za](https://www.sars.gov.za/wp-content/uploads/Legal/Notes/LAPD-IntR-IN-2012-04-Resident-definition-natural-person-physical-presence.pdf) |
| South Korea (`kr`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/republic-of-korea/individual/residence) |
| Spain (`es`) | official | 2026-12-20 | [oecd.org](https://www.oecd.org/tax/automatic-exchange/crs-implementation-and-assistance/tax-residency/Spain-Tax-Residency.pdf)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/spain/individual/residence) |
| Sri Lanka (`lk`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/sri-lanka/individual/residence) |
| Sweden (`se`) | official | 2026-12-20 | [skatteverket.se](https://www.skatteverket.se/skatter/internationellt/main/norge/begrsksky.4.65fc817e1077c25b8328000206.html)<br>[riksdagen.se](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/_he01sku4/)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/sweden/individual/residence) |
| Switzerland (`ch`) | official | 2026-12-20 | [lexfind.ch](https://www.lexfind.ch/tolv/147158/de)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/switzerland/individual/residence) |
| Taiwan (`tw`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/taiwan/individual/residence) |
| Tanzania (`tz`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/tanzania/individual/residence) |
| Thailand (`th`) | official | 2026-12-20 | [rd.go.th](https://rd.go.th/fileadmin/download/english_form/2024/GUIDE_90_67_Complete.pdf)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/thailand/individual/residence) |
| Tunisia (`tn`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/tunisia/individual/residence) |
| Turkey (`tr`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/turkey/individual/residence) |
| Uganda (`ug`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/uganda/individual/residence) |
| Ukraine (`ua`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/ukraine/individual/residence) |
| United Arab Emirates (`ae`) | official | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/United-Arab-Emirates/Individual/Residence)<br>[uaelegislation.gov.ae](https://uaelegislation.gov.ae/en/legislations/1574/download) |
| United Kingdom (`gb`) | official | 2026-12-20 | [gov.uk](https://www.gov.uk/government/publications/rdr3-statutory-residence-test-srt)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/united-kingdom/individual/residence)<br>[gov.uk](https://www.gov.uk/government/publications/rdr3-statutory-residence-test-srt/guidance-note-for-statutory-residence-test-srt-rdr3) |
| United States (`us`) | official | 2026-12-20 | [irs.gov](https://www.irs.gov/individuals/international-taxpayers/substantial-presence-test)<br>[irs.gov](https://www.irs.gov/individuals/international-taxpayers/foreign-earned-income-exclusion-physical-presence-test)<br>[taxsummaries.pwc.com](https://taxsummaries.pwc.com/united-states/individual/residence)<br>[irs.gov](https://www.irs.gov/individuals/international-taxpayers/dual-status-aliens) |
| Uruguay (`uy`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/uruguay/individual/residence) |
| Vietnam (`vn`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/vietnam/individual/residence) |
| Zambia (`zm`) | secondary | 2026-12-20 | [taxsummaries.pwc.com](https://taxsummaries.pwc.com/zambia/individual/residence) |

## Reporting a problem with a source

Open an issue or a pull request that changes the rule file, quoting the official source. See
[CONTRIBUTING.md](../CONTRIBUTING.md).
