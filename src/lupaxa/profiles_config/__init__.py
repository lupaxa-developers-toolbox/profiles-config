"""Load profile configuration files and return each profile as key-value pairs.

The PyPI distribution name is ``lupaxa-profiles-config``. Import this package as ``lupaxa.profiles_config``. There are no runtime dependencies.
"""

from __future__ import annotations

from lupaxa.profiles_config.exceptions import ProfileLookupError
from lupaxa.profiles_config.parser import ConfigHandler
from lupaxa.profiles_config.version import __version__, get_version

__all__ = ["ConfigHandler", "ProfileLookupError", "__version__", "get_version"]
