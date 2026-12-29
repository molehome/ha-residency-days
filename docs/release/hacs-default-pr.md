# Submission to the HACS default repository list

> **Done.** Merged on 29 December 2026 as [hacs/default #16853](https://github.com/hacs/default/pull/16853). Kept as a record: new releases need no new submission.

Do this only after the v0.1.0 GitHub release is published and its checks have passed.

1. Fork `hacs/default` **from your personal account** (the PR must be editable by maintainers, so not from an organisation).
2. In the file `integration`, add this line in alphabetical order:

   ```
   "molehome/ha-residency-days",
   ```

3. Open the pull request with this text:

---

**Title:** Adds new integration [molehome/ha-residency-days]

**Body:**

<!-- Use the template in the hacs/default repository; fill in as below -->

## Checklist

- [x] I'm the owner or a major contributor of this repository
- [x] The repository is public and on GitHub
- [x] It can be added to HACS as a custom repository
- [x] It passes the HACS action and hassfest with no errors or ignores
- [x] It has a full GitHub release (v0.1.0) created after the actions succeeded
- [x] It has brand images in `custom_components/residency_days/brand/`
- [x] The domain `residency_days` does not clash with a core integration
- [x] It has a description, issues enabled and topics
- [x] It has an OSI-approved licence (MIT)

## About this integration

Residency Days counts the days a person spends in each country from their Home Assistant `person` entity and checks them against 97 countries' tax-residency day rules and the Schengen 90/180 limit. Everything runs locally; only country codes are stored, never coordinates.

How it was built: written with an AI assistant (Claude) and reviewed, tested and run on my own Home Assistant by me. It has 69 automated tests (engine and Home Assistant integration), CI with hassfest, the HACS action, ruff and CodeQL, and every country rule cites its sources (see `docs/sources.md`).

## Link to current release

https://github.com/molehome/ha-residency-days/releases/tag/v0.1.0

## Link to successful HACS action (without the `ignore` key)

<link to the Validate workflow run on the release commit>

## Link to successful hassfest action (if integration)

<same Validate run - hassfest job>

---

4. Wait for the automated checks on the PR; fix anything they flag and push to the same fork branch.
