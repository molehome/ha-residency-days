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


def test_docs_up_to_date(tmp_path) -> None:
    before = (ROOT / "docs" / "jurisdictions.md").read_text()
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_docs.py")], check=True, capture_output=True)
    assert (ROOT / "docs" / "jurisdictions.md").read_text() == before, "run scripts/build_docs.py"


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
