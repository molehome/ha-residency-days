# Release checklist

1. Set `version` in `custom_components/residency_days/manifest.json`, and write `docs/release/v<version>.md`, in the same pull request.
2. After merging, confirm the latest Validate run on `main` is green and CodeQL has no alerts.
3. Run the **Release** workflow from the Actions tab. It runs the checks again, tags `main` and publishes the notes with `residency_days.zip`. Releases are immutable once published, and nobody can install one without that file, so never create one by hand.
4. In Home Assistant (Settings → Marketplace → Residency Days), update and restart, to check the release is picked up.
