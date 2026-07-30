"""Loading and lookup of the bundled Material Symbols SVG sources."""

from __future__ import annotations

import json
from functools import lru_cache
from importlib import resources


@lru_cache(maxsize=1)
def _outlined_icons() -> dict[str, str]:
    """Return the mapping of icon name -> outlined SVG source."""
    return _load_data_file("material_icons.json")


@lru_cache(maxsize=1)
def _filled_icons() -> dict[str, str]:
    """Return the mapping of icon name -> filled SVG source."""
    return _load_data_file("material_icons_filled.json")


def _load_data_file(filename: str) -> dict[str, str]:
    data = resources.files("bec_material_icons.data").joinpath(filename).read_text(encoding="utf-8")
    return json.loads(data)


def icon_names(filled: bool = False) -> list[str]:
    """Return the sorted names of all bundled icons.

    Args:
        filled: If True, list the filled variants; otherwise the outlined ones.
    """
    icons = _filled_icons() if filled else _outlined_icons()
    return sorted(icons)


def icon_source(icon_name: str, filled: bool = False) -> str:
    """Return the raw SVG source of an icon.

    Filled icons fall back to the outlined variant when no filled version exists,
    mirroring how Material Symbols publishes a smaller filled set.

    Args:
        icon_name: Name of the Material Symbols icon (e.g. ``"home"``).
        filled: Whether to prefer the filled variant.

    Raises:
        KeyError: If the icon does not exist in either set.
    """
    if filled:
        source = _filled_icons().get(icon_name)
        if source is not None:
            return source
    try:
        return _outlined_icons()[icon_name]
    except KeyError:
        raise KeyError(
            f"Unknown material icon {icon_name!r}. "
            "See https://fonts.google.com/icons for available names."
        ) from None


def clear_icon_cache() -> None:
    """Drop the in-memory icon tables so they are reloaded on next use."""
    _outlined_icons.cache_clear()
    _filled_icons.cache_clear()
