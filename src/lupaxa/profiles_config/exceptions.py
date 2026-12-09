"""Errors raised when a profile configuration cannot be read back."""

from __future__ import annotations


class ProfileLookupError(KeyError):
    """A profile or a key is not in the loaded configuration.

    This is a ``KeyError``. ``str(error)`` is the message without an extra pair of quotes.
    """

    def __str__(self) -> str:
        if len(self.args) == 1 and isinstance(self.args[0], str):
            return self.args[0]
        return Exception.__str__(self)
