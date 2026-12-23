import json

import pytest

from kognita import config_manager


@pytest.fixture
def config_file(monkeypatch, tmp_path):
    path = tmp_path / "config.json"
    monkeypatch.setattr(config_manager, "CONFIG_FILE", path)
    return path


def test_missing_file_creates_defaults(config_file):
    cm = config_manager.ConfigManager()
    assert config_file.exists()
    assert cm.get("settings.idle_threshold_seconds") == 180
    assert cm.get("app_state.first_run") is True


def test_saved_values_survive_a_reload(config_file):
    cm = config_manager.ConfigManager()
    cm.set("settings.language", "en")
    cm.set("settings.notification_settings.enable_goal_notifications", False)
    again = config_manager.ConfigManager()
    assert again.get("settings.language") == "en"
    assert again.get("settings.notification_settings.enable_goal_notifications") is False


def test_new_default_keys_are_merged_into_old_files(config_file):
    config_file.write_text(json.dumps({"settings": {"language": "en"}}), encoding="utf-8")
    cm = config_manager.ConfigManager()
    assert cm.get("settings.language") == "en"
    assert cm.get("settings.data_retention_days") == 365
    assert cm.get("app_state.first_run") is True


def test_corrupt_file_falls_back_to_defaults(config_file):
    config_file.write_text("{not json", encoding="utf-8")
    cm = config_manager.ConfigManager()
    assert cm.get("settings.language") == "tr"
    assert json.loads(config_file.read_text(encoding="utf-8"))["settings"]["language"] == "tr"


def test_get_returns_default_for_unknown_paths(config_file):
    cm = config_manager.ConfigManager()
    assert cm.get("settings.nope", 7) == 7
    assert cm.get("settings.language.deeper", "x") == "x"
