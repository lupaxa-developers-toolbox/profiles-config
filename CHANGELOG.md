# Changelog

## 0.0.0

Initial release of the library that loads a profile configuration file and returns each profile as key-value pairs.

`[DEFAULT]` supplies values inherited by every profile, and a profile key replaces the inherited one. A `#` or `;` is a comment only at the start of a line or after a space. An indented line continues the previous value.

`set_value` and `write` save the stored profiles. A missing profile or key raises `ProfileLookupError`.
