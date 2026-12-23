import sys

from kognita import paths


def test_source_checkout_keeps_files_in_project_folder(monkeypatch):
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert paths.data_dir() == paths.PROJECT_ROOT
    assert paths.data_file("config.json") == paths.PROJECT_ROOT / "config.json"


def test_frozen_build_uses_user_data_folder(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(paths.sys, "platform", "linux")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr(paths, "PROJECT_ROOT", tmp_path / "bundle")
    monkeypatch.setattr(sys, "executable", str(tmp_path / "bundle" / "Kognita.exe"))
    target = paths.data_file("kognita_data.db")
    assert target == tmp_path / "kognita" / "kognita_data.db"
    assert target.parent.is_dir()


def test_frozen_build_copies_a_legacy_file_once(monkeypatch, tmp_path):
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "config.json").write_text('{"old": true}', encoding="utf-8")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(paths.sys, "platform", "linux")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setattr(paths, "PROJECT_ROOT", bundle)
    monkeypatch.setattr(sys, "executable", str(bundle / "Kognita.exe"))

    target = paths.data_file("config.json")
    assert target.read_text(encoding="utf-8") == '{"old": true}'

    target.write_text('{"new": true}', encoding="utf-8")
    assert paths.data_file("config.json").read_text(encoding="utf-8") == '{"new": true}'


def test_windows_uses_appdata(monkeypatch, tmp_path):
    monkeypatch.setattr(paths.sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert paths.user_data_dir() == tmp_path / "Kognita"
