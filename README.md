<p align="center">
  <a href="https://github.com/lupaxa-developers-toolbox">
    <img src="https://raw.githubusercontent.com/the-lupaxa-project/brand-assets/master/logos/organisations/developers-toolbox/readme-logo.png" alt="Developers Toolbox" />
  </a>
</p>

<h1 align="center">Profiles Config</h1>

Profiles Config loads a configuration file whose sections are profiles. It returns the key-value pairs in each profile, or the whole file as a dictionary.

The PyPI name is `lupaxa-profiles-config`. The import path is `lupaxa.profiles_config`.

A `#` or `;` starts a comment when it is the first non-space character on the line, or when a space comes before it. `abc#123` is kept. Spaces around a profile name, a key, and a value are stripped. `%` is not expanded.

## Install

```bash
pip install lupaxa-profiles-config
```

Requires Python 3.11 or newer.

From a checkout of this repository:

```bash
pip install -e .
```

## Usage

```python
from lupaxa.profiles_config import ConfigHandler

handler = ConfigHandler("config.ini")
print(handler.list_profiles())
print(handler.get_profile("profile name 1"))
print(handler.get_value("profile name 1", "some key"))
print(handler.display_config())
print(handler.get_config())
```

## Example File

```ini
[  profile name 1  ]
# This is a comment for some key
some key = some value

[profile name 2]  # Comment 1
keys1 = value
keys2 = another value  # comment 2
```

> **Note:** Spaces around `profile name 1` are removed when the file is loaded. The stored name is `profile name 1`.

## What it Returns

`get_config` returns one dictionary per profile. Profile names and keys are lowercase unless `preserve_case=True`.

```python
ConfigHandler("config.ini").get_config()
```

```text
{
    "profile name 1": {
        "some key": "some value"
    },
    "profile name 2": {
        "keys1": "value",
        "keys2": "another value"
    }
}
```

`display_config` returns that same data as configuration text, with one blank line between profiles:

```text
[profile name 1]
some key = some value

[profile name 2]
keys1 = value
keys2 = another value
```

`list_profiles` returns `["profile name 1", "profile name 2"]`. `get_profile("profile name 1")` returns `{"some key": "some value"}`. `get_value("profile name 1", "some key")` returns `some value`.

An empty file, or a file that contains only comments, returns `{}`.

## Continued Values

An indented line is part of the value above it. A blank line ends that value.

```ini
[job]
note = hello
  world
```

`get_value("job", "note")` returns `hello` and `world` joined by a newline. `display_config` writes the second line indented by two spaces, so loading that text again returns the same value.

## The Default Profile

`[DEFAULT]` is optional. When it is present, every profile inherits its keys, and a key on that profile replaces the inherited value.

`list_profiles` and `get_config` leave the defaults profile out. `get_profile("default")` returns only the shared keys.

```ini
[DEFAULT]
permissions = READ

[reader]
name = ada

[editor]
permissions = WRITE
```

`get_value("reader", "permissions")` returns `READ`. `get_value("editor", "permissions")` returns `WRITE`. `get_value("reader", "name")` returns `ada`.

`display_config` writes `[default]` once, then each profile with only the keys set on that profile. `reader` does not repeat `permissions`. With `preserve_case=True` the defaults heading stays `DEFAULT`.

`set_value("default", "permissions", "READ")` changes the shared value. `set_value("editor", "permissions", "WRITE")` sets an override.

## Writing Changes

`set_value` stores a value and creates the profile when it is missing. An existing key is replaced. `write()` writes the stored profiles back to the loaded path. `write("other.ini")` writes that path and leaves the loaded file untouched.

```python
handler = ConfigHandler("config.ini")
handler.set_value("profile name 2", "keys1", "changed")
handler.write()
```

Comments from the original file are not written back. The file becomes the same text as `display_config()`.

## Case

The default stores profile names and keys in lowercase, and lookups do the same. `get_value("Profile Name 2", "Keys1")` finds `keys1` in `profile name 2`.

```python
ConfigHandler("config.ini", preserve_case=True).get_config()
```

With `preserve_case=True`, `KeyA` stays `KeyA`. A lookup must use that same spelling after surrounding spaces are stripped.

## Errors

A missing file raises `FileNotFoundError`:

```text
Config file 'config.ini' does not exist.
```

Two profiles that share a stored name raise `ValueError`. That includes an exact repeat of `[job]`, and `[Foo]` together with `[foo]` when names are lowercased:

```text
Duplicate profile name 'foo' found.
```

Two keys that share a stored name in one profile raise `ValueError`. An exact repeat of `name`, and `Name` together with `name` when keys are lowercased, both use this message:

```text
Duplicate key 'name' found in section 'job'
```

A line with no `=` or `:`, or a key that appears before the first profile, raises `ValueError`. The message starts with `Error parsing config file:`.

A missing profile or key raises `ProfileLookupError`. That exception is a `KeyError`, and printing it shows the message once:

```text
Profile 'gone' not found
Key 'gone' not found in profile 'profile name 1'
```

<a href="https://github.com/the-lupaxa-project">
  <img src="https://raw.githubusercontent.com/the-lupaxa-project/brand-assets/master/logos/components/footer-for-child-orgs.svg" alt="The Lupaxa Project Footer" width="100%" />
</a>
