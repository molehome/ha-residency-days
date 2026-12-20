"""Fixtures."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in every test."""
    return


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Give every test its own database file."""
    monkeypatch.setattr("custom_components.residency_days.DB_FILENAME", str(tmp_path / "residency_days.db"))
