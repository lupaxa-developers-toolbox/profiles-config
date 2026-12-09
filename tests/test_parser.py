"""ConfigHandler loads profiles, strips comments, and reports duplicates."""

from __future__ import annotations

from pathlib import Path

import pytest

from lupaxa.profiles_config import ConfigHandler, ProfileLookupError

_SAMPLE = """
# header
[  profile1  ]
key1 = value1
key2 = value2  # inline

; ignored
[profile2]
keyA = valueA
keyB = valueB
[profile3]
keyX = valueX
keyY = valueY
"""


@pytest.fixture
def config_file(tmp_path: Path) -> Path:
    path = tmp_path / "config.ini"
    path.write_text(_SAMPLE, encoding="utf-8")
    return path


def test_list_profiles_lowercases_names(config_file: Path) -> None:
    handler = ConfigHandler(config_file)
    assert handler.list_profiles() == ["profile1", "profile2", "profile3"]


def test_get_config_lowercases_keys(config_file: Path) -> None:
    handler = ConfigHandler(config_file)
    assert handler.get_config() == {
        "profile1": {"key1": "value1", "key2": "value2"},
        "profile2": {"keya": "valueA", "keyb": "valueB"},
        "profile3": {"keyx": "valueX", "keyy": "valueY"},
    }


def test_get_profile_and_value_accept_either_case(config_file: Path) -> None:
    handler = ConfigHandler(config_file)
    assert handler.get_profile("Profile1") == {"key1": "value1", "key2": "value2"}
    assert handler.get_value("profile1", "Key2") == "value2"


def test_preserve_case_keeps_profile_and_key_case(config_file: Path) -> None:
    handler = ConfigHandler(config_file, preserve_case=True)
    assert handler.get_config() == {
        "profile1": {"key1": "value1", "key2": "value2"},
        "profile2": {"keyA": "valueA", "keyB": "valueB"},
        "profile3": {"keyX": "valueX", "keyY": "valueY"},
    }
    assert handler.display_config() == "\n".join(
        [
            "[profile1]",
            "key1 = value1",
            "key2 = value2",
            "",
            "[profile2]",
            "keyA = valueA",
            "keyB = valueB",
            "",
            "[profile3]",
            "keyX = valueX",
            "keyY = valueY",
        ]
    )


def test_display_config_uses_stored_case(config_file: Path) -> None:
    handler = ConfigHandler(config_file)
    assert handler.display_config() == "\n".join(
        [
            "[profile1]",
            "key1 = value1",
            "key2 = value2",
            "",
            "[profile2]",
            "keya = valueA",
            "keyb = valueB",
            "",
            "[profile3]",
            "keyx = valueX",
            "keyy = valueY",
        ]
    )


def test_preprocess_file_drops_comments_and_keeps_case(config_file: Path) -> None:
    handler = ConfigHandler(config_file)
    assert handler.preprocess_file() == "\n".join(
        [
            "[  profile1  ]",
            "key1 = value1",
            "key2 = value2",
            "[profile2]",
            "keyA = valueA",
            "keyB = valueB",
            "[profile3]",
            "keyX = valueX",
            "keyY = valueY",
        ]
    )


def test_spaces_inside_a_profile_name_are_kept(tmp_path: Path) -> None:
    path = tmp_path / "named.ini"
    path.write_text("[  profile name 1  ]\nsome key = some value\n", encoding="utf-8")
    handler = ConfigHandler(path, preserve_case=True)
    assert handler.get_config() == {"profile name 1": {"some key": "some value"}}


def test_percent_in_a_value_stays_literal(tmp_path: Path) -> None:
    path = tmp_path / "percent.ini"
    path.write_text("[job]\ncomplete = 100%\n", encoding="utf-8")
    assert ConfigHandler(path).get_value("job", "complete") == "100%"


def test_missing_file_names_the_path(tmp_path: Path) -> None:
    missing = tmp_path / "missing.ini"
    with pytest.raises(FileNotFoundError, match="does not exist"):
        ConfigHandler(missing)


def test_duplicate_profile_names_raise(tmp_path: Path) -> None:
    path = tmp_path / "dup-profile.ini"
    path.write_text("[Foo]\na = 1\n[foo]\nb = 2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate profile name 'foo'"):
        ConfigHandler(path)


def test_duplicate_keys_raise(tmp_path: Path) -> None:
    path = tmp_path / "dup-key.ini"
    path.write_text("[job]\nName = one\nname = two\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate key 'name' found in section 'job'"):
        ConfigHandler(path)


def test_missing_profile_and_key_raise_key_error(config_file: Path) -> None:
    handler = ConfigHandler(config_file)
    with pytest.raises(ProfileLookupError, match="Profile 'gone' not found") as missing_profile:
        handler.get_profile("gone")
    assert str(missing_profile.value) == "Profile 'gone' not found"
    assert isinstance(missing_profile.value, KeyError)
    with pytest.raises(ProfileLookupError, match="Key 'gone' not found in profile 'profile1'") as missing_key:
        handler.get_value("profile1", "gone")
    assert str(missing_key.value) == "Key 'gone' not found in profile 'profile1'"
    with pytest.raises(ProfileLookupError, match="Profile 'gone' not found"):
        handler.get_value("gone", "key1")


def test_hash_and_semicolon_inside_a_value_stay(tmp_path: Path) -> None:
    path = tmp_path / "literal.ini"
    path.write_text("[job]\ntoken = abc#123\npath = a;b\nnote = hello  # comment\n", encoding="utf-8")
    handler = ConfigHandler(path)
    assert handler.get_value("job", "token") == "abc#123"
    assert handler.get_value("job", "path") == "a;b"
    assert handler.get_value("job", "note") == "hello"


def test_indented_line_continues_the_value(tmp_path: Path) -> None:
    path = tmp_path / "continued.ini"
    path.write_text("[job]\nnote = hello\n  world\n", encoding="utf-8")
    handler = ConfigHandler(path)
    assert handler.get_value("job", "note") == "hello\nworld"
    assert "  world" in handler.display_config()


def test_default_values_apply_until_a_profile_overrides_them(tmp_path: Path) -> None:
    path = tmp_path / "default.ini"
    path.write_text("[DEFAULT]\npermissions = READ\nuser = admin\n\n[reader]\nname = ada\n\n[editor]\npermissions = WRITE\n", encoding="utf-8")
    handler = ConfigHandler(path)
    assert handler.list_profiles() == ["reader", "editor"]
    assert handler.get_profile("default") == {"permissions": "READ", "user": "admin"}
    assert handler.get_value("reader", "permissions") == "READ"
    assert handler.get_value("editor", "permissions") == "WRITE"
    assert handler.get_value("reader", "user") == "admin"
    assert handler.get_config() == {
        "reader": {"permissions": "READ", "user": "admin", "name": "ada"},
        "editor": {"permissions": "WRITE", "user": "admin"},
    }
    assert handler.display_config() == "\n".join(
        [
            "[default]",
            "permissions = READ",
            "user = admin",
            "",
            "[reader]",
            "name = ada",
            "",
            "[editor]",
            "permissions = WRITE",
        ]
    )
    preserved = ConfigHandler(path, preserve_case=True)
    assert preserved.list_profiles() == ["reader", "editor"]
    assert preserved.get_profile("DEFAULT")["permissions"] == "READ"
    assert preserved.get_value("editor", "permissions") == "WRITE"


def test_empty_file_has_no_profiles(tmp_path: Path) -> None:
    path = tmp_path / "empty.ini"
    path.write_text("# only a comment\n\n", encoding="utf-8")
    handler = ConfigHandler(path)
    assert handler.get_config() == {}
    assert handler.list_profiles() == []
    assert handler.display_config() == ""


def test_exact_duplicate_profile_uses_the_same_message(tmp_path: Path) -> None:
    path = tmp_path / "dup-exact.ini"
    path.write_text("[job]\na = 1\n[job]\nb = 2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate profile name 'job' found."):
        ConfigHandler(path)


def test_exact_duplicate_key_uses_the_same_message(tmp_path: Path) -> None:
    path = tmp_path / "dup-exact-key.ini"
    path.write_text("[job]\nname = one\nname = two\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate key 'name' found in section 'job'"):
        ConfigHandler(path)


def test_line_without_a_separator_is_a_parse_error(tmp_path: Path) -> None:
    path = tmp_path / "broken.ini"
    path.write_text("[job]\nnot a pair\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Error parsing config file"):
        ConfigHandler(path)


def test_key_before_a_profile_is_a_parse_error(tmp_path: Path) -> None:
    path = tmp_path / "header.ini"
    path.write_text("name = build\n[job]\nx = 1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Error parsing config file"):
        ConfigHandler(path)


def test_set_value_and_write_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "edit.ini"
    path.write_text("[job]\n# keep me out\nname = old\n", encoding="utf-8")
    handler = ConfigHandler(path)
    handler.set_value("Job", "Name", "build")
    handler.set_value("other", "note", "hello\nworld")
    other = tmp_path / "copy.ini"
    handler.write(other)
    assert "keep me out" in path.read_text(encoding="utf-8")
    assert "keep me out" not in other.read_text(encoding="utf-8")
    reloaded = ConfigHandler(other)
    assert reloaded.get_value("job", "name") == "build"
    assert reloaded.get_value("other", "note") == "hello\nworld"
    handler.write()
    assert "keep me out" not in path.read_text(encoding="utf-8")
    assert ConfigHandler(path).get_value("other", "note") == "hello\nworld"
