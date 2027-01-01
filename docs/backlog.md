# Backlog

Known problems and ideas that are not being worked on yet. Remove an entry in the pull request that deals with it, and record any change in behaviour in [decisions.md](decisions.md).

---

**B1. A restart can make a silent phone look as if it has just reported** (added 2027-01-01, found in 0.1.4) - open, not urgent.

- *Problem:* Residency Days stops recording once the phone has been silent for 12 hours (24 at home), judged by `last_reported` on the source, its tracker and the other entities on the phone (`last_heard` in `coordinator.py`; D25). When Home Assistant restarts, restored entities appear to get a new `last_reported`, so the silence is counted from the restart.
- *Effect:* if the phone is off or has no data when Home Assistant restarts, its last known country can go on being recorded for up to 12 more hours (24 at home), and the gap sensor turns on later than it should. Around a border crossing or a flight that could add a day in the wrong country. Until this is fixed, correct such a day by hand ([adding-days.md](adding-days.md)).
- *Status:* seen in the restart times of a live system and by reading the code; not yet reproduced in a test.
- *To do:* write a test that restarts Home Assistant while the phone is silent, then stop counting a restored state as a report from the phone.
