"""Tests for setup.py config migration."""

import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import setup  # noqa: E402

TEMPLATE = json.loads((Path(__file__).parent.parent / "config.template.json").read_text())


def test_template_points_at_general_vault():
    assert TEMPLATE["obsidian_vault_path"].endswith("Documents/general/1 🎯 Projects")
    assert TEMPLATE["obsidian_archive_path"].endswith("Documents/general/4 🗃️ Archive/Projects")


def test_migrates_removed_projects_vault_paths():
    config = dict(setup.REMOVED_OBSIDIAN_PATHS)
    setup.migrate_obsidian_paths(config, TEMPLATE)
    assert config["obsidian_vault_path"] == TEMPLATE["obsidian_vault_path"]
    assert config["obsidian_archive_path"] == TEMPLATE["obsidian_archive_path"]


def test_migrates_expanded_form_of_old_path():
    config = {
        "obsidian_vault_path": str(Path.home() / "Library/Mobile Documents/iCloud~md~obsidian/Documents/projects"),
    }
    setup.migrate_obsidian_paths(config, TEMPLATE)
    assert config["obsidian_vault_path"] == TEMPLATE["obsidian_vault_path"]


def test_leaves_custom_paths_alone():
    config = {
        "obsidian_vault_path": "~/somewhere/else",
        "obsidian_archive_path": "~/somewhere/else/Archive",
    }
    setup.migrate_obsidian_paths(config, TEMPLATE)
    assert config["obsidian_vault_path"] == "~/somewhere/else"
    assert config["obsidian_archive_path"] == "~/somewhere/else/Archive"


LINEAR_STATUSES = [
    {"id": "b", "name": "Backlog", "type": "backlog"},
    {"id": "s", "name": "In Progress", "type": "started"},
    {"id": "d", "name": "Completed", "type": "completed"},
    {"id": "c", "name": "Canceled", "type": "canceled"},
]


def resolve(monkeypatch, nodes):
    monkeypatch.setattr(setup, "linear_graphql", lambda *a, **k: {"projectStatuses": {"nodes": nodes}})
    config = {}
    setup.resolve_linear_statuses("token", config)
    return config["linear"]["statuses"]


def test_resolves_cancelled_status(monkeypatch):
    assert "Cancelled" in TEMPLATE["linear"]["statuses"]
    assert resolve(monkeypatch, LINEAR_STATUSES) == {
        "Not Started": "b", "In Progress": "s", "Done": "d", "Cancelled": "c",
    }


def test_closed_statuses_never_fall_back_to_an_open_one(monkeypatch):
    statuses = resolve(monkeypatch, LINEAR_STATUSES[:2])
    assert statuses["Done"] == ""
    assert statuses["Cancelled"] == ""
