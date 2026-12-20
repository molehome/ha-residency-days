"""Consistency checks between rules, translations, docs and services."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import yaml

ROOT = Path(__file__).parent.parent
COMP = ROOT / "custom_components" / "residency_days"


def test_every_fact_has_a_translation() -> None:
    en = json.loads((COMP / "translations" / "en.json").read_text())
    labels = en["options"]["step"]["facts"]["data"]
    for path in (COMP / "rules").glob("*.yaml"):
        for fact in yaml.safe_load(path.read_text()).get("facts", []) or []:
            assert fact["id"] in labels, f"{fact['id']} missing from translations"


def test_services_documented() -> None:
    en = json.loads((COMP / "translations" / "en.json").read_text())
    services = yaml.safe_load((COMP / "services.yaml").read_text())
    for name, spec in services.items():
        assert name in en["services"]
        for field in spec.get("fields", {}):
            assert field in en["services"][name]["fields"], f"{name}.{field}"


def test_icons_cover_entities_and_services() -> None:
    en = json.loads((COMP / "translations" / "en.json").read_text())
    icons = json.loads((COMP / "icons.json").read_text())
    for platform, keys in en["entity"].items():
        assert set(keys) == set(icons["entity"][platform]), platform
    assert set(yaml.safe_load((COMP / "services.yaml").read_text())) == set(icons["services"])


def test_docs_up_to_date(tmp_path) -> None:
    files = [ROOT / "docs" / "jurisdictions.md", ROOT / "docs" / "sources.md", ROOT / "README.md"]
    before = [f.read_text() for f in files]
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_docs.py")], check=True, capture_output=True)
    for f, old in zip(files, before, strict=True):
        assert f.read_text() == old, f"run scripts/build_docs.py ({f.name} is out of date)"


def test_translations_up_to_date() -> None:
    path = COMP / "translations" / "en.json"
    before = path.read_text()
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_translations.py")], check=True, capture_output=True)
    assert path.read_text() == before, "run scripts/build_translations.py"


def test_rule_age_script_runs() -> None:
    out = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_rule_age.py"), "100000"], capture_output=True, text=True
    )
    assert out.returncode == 0, out.stdout + out.stderr


def test_manifest_and_hacs() -> None:
    manifest = json.loads((COMP / "manifest.json").read_text())
    assert manifest["domain"] == "residency_days"
    assert manifest["requirements"] == []
    assert json.loads((ROOT / "hacs.json").read_text())["name"] == manifest["name"]


def test_bundled_data_matches_provenance() -> None:
    """A change to the bundled map data must come with a matching provenance record (reviewable in PRs)."""
    import hashlib

    data = COMP / "data"
    prov = json.loads((data / "provenance.json").read_text())
    for name, digest in prov["outputs"].items():
        assert hashlib.sha256((data / name).read_bytes()).hexdigest() == digest, name
    assert set(prov["outputs"]) == {p.name for p in data.iterdir() if p.name != "provenance.json"}
