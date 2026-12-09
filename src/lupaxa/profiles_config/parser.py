"""Load a profile configuration file into sections of key-value pairs."""

from __future__ import annotations

import configparser
import os
import re

from lupaxa.profiles_config.exceptions import ProfileLookupError

_INLINE_COMMENT = re.compile(r"(^|\s)[#;]")
_UNUSED_DEFAULT = "\0"


class _LiteralConfigParser(configparser.ConfigParser):
    """Keep profile and key text exactly as written."""

    def optionxform(self, optionstr: str) -> str:
        return optionstr


def _parser() -> _LiteralConfigParser:
    """Return a parser that does not treat ``DEFAULT`` as a special section."""
    return _LiteralConfigParser(
        interpolation=None,
        comment_prefixes=("#", ";"),
        inline_comment_prefixes=("#", ";"),
        default_section=_UNUSED_DEFAULT,
        empty_lines_in_values=False,
    )


def _display_value(value: str) -> str:
    """Return a value, indenting every line after the first so it stays one value."""
    parts = value.split("\n")
    if len(parts) == 1:
        return parts[0]
    continued = [f"  {part}" for part in parts[1:]]
    return "\n".join([parts[0], *continued])


class ConfigHandler:
    """A configuration file whose sections are profiles.

    A ``#`` or ``;`` starts a comment only when it is the first non-space character on the line, or when a space comes before it.
    ``abc#123`` stays intact. An indented line continues the previous value. ``[DEFAULT]`` holds values inherited by every profile, and a profile key replaces the inherited one.
    Unless ``preserve_case`` is true, profile names and keys are stored in lowercase. ``%`` is not interpolated.
    """

    def __init__(self, filepath: str | os.PathLike[str], preserve_case: bool = False) -> None:
        """Load ``filepath`` and parse it."""
        self.filepath = os.fspath(filepath)
        self.preserve_case = preserve_case
        self.config = _parser()
        self.load_config()

    def _stored(self, name: str) -> str:
        """Return the stored form of a profile or key name."""
        stripped = name.strip()
        if self.preserve_case:
            return stripped
        return stripped.lower()

    def _is_default_name(self, name: str) -> bool:
        """Return whether ``name`` is the shared defaults profile."""
        return name.strip().lower() == "default"

    def _defaults_section(self) -> str | None:
        """Return the stored defaults profile name, when the file has one."""
        for section in self.config.sections():
            if self._is_default_name(section):
                return section
        return None

    def _default_items(self) -> dict[str, str]:
        """Return the shared defaults. An absent defaults profile contributes nothing."""
        section = self._defaults_section()
        if section is None:
            return {}
        return dict(self.config.items(section))

    def _profile_sections(self) -> list[str]:
        """Return profile names in file order, leaving out the defaults profile."""
        return [section for section in self.config.sections() if not self._is_default_name(section)]

    def preprocess_file(self) -> str:
        """Return the file with comments removed and indentation kept.

        A blank line and a full-line comment are dropped. A continued value keeps the spaces that mark it as a continuation.
        """
        with open(self.filepath, encoding="utf-8") as handle:
            lines = handle.readlines()
        processed: list[str] = []
        for line in lines:
            if not line.strip() or line.strip()[0] in "#;":
                continue
            match = _INLINE_COMMENT.search(line)
            if match:
                line = line[: match.start()]
            kept = line.rstrip()
            if kept.strip():
                processed.append(kept)
        return "\n".join(processed)

    def load_config(self) -> None:
        """Parse the file and replace the stored profiles.

        Raises ``FileNotFoundError`` when the file is missing, and ``ValueError`` when a profile or key is duplicated or the text cannot be parsed.
        """
        if not os.path.exists(self.filepath):
            raise FileNotFoundError(f"Config file '{self.filepath}' does not exist.")
        raw = _parser()
        try:
            with open(self.filepath, encoding="utf-8") as handle:
                raw.read_file(handle)
        except configparser.DuplicateSectionError as exc:
            raise ValueError(f"Duplicate profile name '{self._stored(exc.section)}' found.") from exc
        except configparser.DuplicateOptionError as exc:
            found = f"Duplicate key '{self._stored(exc.option)}' found in section '{self._stored(exc.section)}'"
            raise ValueError(found) from exc
        except configparser.Error as exc:
            raise ValueError(f"Error parsing config file: {exc}") from exc

        cleaned = _parser()
        seen_sections: set[str] = set()
        for section in raw.sections():
            clean_section = self._stored(section)
            identity = "default" if self._is_default_name(clean_section) else clean_section
            if identity in seen_sections:
                label = "default" if identity == "default" and not self.preserve_case else clean_section
                raise ValueError(f"Duplicate profile name '{label}' found.")
            seen_sections.add(identity)
            cleaned.add_section(clean_section)
            keys_seen: set[str] = set()
            for key, value in raw.items(section):
                clean_key = self._stored(key)
                if clean_key in keys_seen:
                    raise ValueError(f"Duplicate key '{clean_key}' found in section '{clean_section}'")
                keys_seen.add(clean_key)
                cleaned.set(clean_section, clean_key, value)
        self.config = cleaned

    def _merged(self, section: str) -> dict[str, str]:
        """Return defaults overlaid with the keys stored on ``section``."""
        merged = self._default_items()
        merged.update(self.config.items(section))
        return merged

    def get_config(self) -> dict[str, dict[str, str]]:
        """Return every profile with defaults already applied.

        The defaults profile is not one of the entries. Its keys appear inside each profile, and a profile key replaces a default of the same name.
        """
        return {section: self._merged(section) for section in self._profile_sections()}

    def get_profile(self, profile_name: str) -> dict[str, str]:
        """Return the key-value pairs for one profile, including inherited defaults."""
        name = self._stored(profile_name)
        if self._is_default_name(name):
            section = self._defaults_section()
            if section is None:
                raise ProfileLookupError(f"Profile '{profile_name.strip()}' not found")
            return dict(self.config.items(section))
        if self.config.has_section(name):
            return self._merged(name)
        raise ProfileLookupError(f"Profile '{profile_name.strip()}' not found")

    def get_value(self, profile_name: str, key_name: str) -> str:
        """Return one value from a profile, using a default when the profile does not set it."""
        profile = self.get_profile(profile_name)
        key = self._stored(key_name)
        if key in profile:
            return profile[key]
        raise ProfileLookupError(f"Key '{key_name.strip()}' not found in profile '{profile_name.strip()}'")

    def list_profiles(self) -> list[str]:
        """Return the profile names in file order, not including the defaults profile."""
        return self._profile_sections()

    def set_value(self, profile_name: str, key_name: str, value: str) -> None:
        """Store ``value`` under ``key_name`` in ``profile_name``.

        The profile is created when it is missing. An existing key is replaced. Setting a key on the defaults profile changes the value inherited by every profile.
        """
        name = self._stored(profile_name)
        key = self._stored(key_name)
        if not name:
            raise ValueError("Profile name is empty.")
        if not key:
            raise ValueError("Key name is empty.")
        if self._is_default_name(name):
            section = self._defaults_section()
            if section is None:
                self.config.add_section(name)
                section = name
        else:
            section = name
            if not self.config.has_section(section):
                self.config.add_section(section)
        self.config.set(section, key, value)

    def display_config(self) -> str:
        """Return the stored profiles as configuration text.

        The defaults profile is written first, and each other profile lists only the keys set on that profile.
        """
        lines: list[str] = []
        sections = self.config.sections()
        defaults = self._defaults_section()
        ordered = ([defaults] if defaults is not None else []) + [section for section in sections if section != defaults]
        for section in ordered:
            lines.append(f"[{section}]")
            for key, value in self.config.items(section):
                lines.append(f"{key} = {_display_value(value)}")
            lines.append("")
        return "\n".join(lines).strip()

    def write(self, filepath: str | os.PathLike[str] | None = None) -> None:
        """Write the stored profiles to ``filepath``, or back to the loaded path.

        Comments from the original file are not kept. A value that continues onto another line is indented so it reads back as one value.
        """
        target = self.filepath if filepath is None else os.fspath(filepath)
        text = self.display_config()
        if text:
            text += "\n"
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(text)
