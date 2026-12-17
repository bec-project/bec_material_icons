"""Google Material Symbols icons as QIcons/QPixmaps for Qt (qtpy) applications.

The package bundles the outlined and filled Material Symbols sets as SVG sources
and renders them through a palette-aware ``QIconEngine``:

    from bec_material_icons import material_icon

    button.setIcon(material_icon("home", convert_to_pixmap=False))
    label.setPixmap(material_icon("palette", size=(32, 32), color="#3b82f6"))

Icons with no explicit color follow the application palette, including the
disabled state, so they adapt to theme changes automatically.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal, overload

from qtpy.QtCore import QSize
from qtpy.QtGui import QColor, QGuiApplication, QIcon, QPixmap

from bec_material_icons._engine import SvgIconEngine, _color_to_svg_fill, icon_from_engine
from bec_material_icons._icons import clear_icon_cache, icon_names, icon_source
from bec_material_icons._svg import set_fill, set_rotation, set_size

__version__ = "0.1.0"

IconColor = str | tuple | list | QColor | dict[Literal["dark", "light"], str] | None

__all__ = [
    "IconColor",
    "material_icon",
    "material_icon_svg",
    "icon_names",
    "icon_source",
    "clear_icon_cache",
    "SvgIconEngine",
    "icon_from_engine",
]


@overload
def material_icon(
    icon_name: str,
    size: tuple | list | QSize | None = None,
    color: IconColor | Callable[[], IconColor] = None,
    rotate: int = 0,
    mode: QIcon.Mode | None = None,
    filled: bool = False,
    convert_to_pixmap: Literal[True] = True,
) -> QPixmap: ...


@overload
def material_icon(
    icon_name: str,
    size: tuple | list | QSize | None = None,
    color: IconColor | Callable[[], IconColor] = None,
    rotate: int = 0,
    mode: QIcon.Mode | None = None,
    filled: bool = False,
    convert_to_pixmap: Literal[False] = False,
) -> QIcon: ...


def material_icon(
    icon_name: str,
    size: tuple | list | QSize | None = None,
    color: IconColor | Callable[[], IconColor] = None,
    rotate: int = 0,
    mode: QIcon.Mode | None = None,
    filled: bool = False,
    convert_to_pixmap: bool = True,
) -> QPixmap | QIcon:
    """Return a QPixmap or QIcon of a Material Symbols icon.

    Args:
        icon_name: Name of the Material icon; see https://fonts.google.com/icons.
        size: Size of the returned pixmap in device-independent pixels (ignored for QIcon
            output). The pixmap is rendered for the device pixel ratio of the application,
            so it stays sharp on HiDPI screens. Defaults to 50x50.
        color: Icon color as hex string, RGB(A) sequence, or QColor. When None, the icon
            follows the application palette (theme-aware). A ``{"dark": ..., "light": ...}``
            mapping picks the entry matching the current palette. A callable returning one
            of these is called at every paint of a QIcon, e.g. to follow an application theme.
        rotate: Rotation in degrees around the icon center.
        mode: QIcon mode used when rendering the pixmap (e.g. QIcon.Mode.Disabled).
        filled: Use the filled variant when available (falls back to outlined).
        convert_to_pixmap: Return a QPixmap when True (default), else a QIcon.

    Raises:
        KeyError: If the icon name does not exist.
    """
    svg = icon_source(icon_name, filled=filled)
    if rotate:
        svg = set_rotation(svg, rotate)

    engine = SvgIconEngine(svg, color=color)
    if not convert_to_pixmap:
        return icon_from_engine(engine)

    if size is None:
        size = QSize(50, 50)
    elif not isinstance(size, QSize):
        size = QSize(*size)
    ratio = _device_pixel_ratio()
    pixmap = engine.pixmap(size * ratio, mode, QIcon.State.Off)
    pixmap.setDevicePixelRatio(ratio)
    return pixmap


def _device_pixel_ratio() -> float:
    """Device pixel ratio pixmaps are rendered for (1 without a GUI application)."""
    app = QGuiApplication.instance()
    return app.devicePixelRatio() if app is not None else 1.0


def material_icon_svg(
    icon_name: str,
    size: tuple[int, int] | None = None,
    color: IconColor | Callable[[], IconColor] = None,
    rotate: int = 0,
    filled: bool = False,
) -> str:
    """Return the SVG source of a Material icon with color/size/rotation applied.

    Useful for consumers that need SVG files rather than QIcons — for example
    generating ``url(...)`` references in Qt stylesheets.
    """
    svg = icon_source(icon_name, filled=filled)
    if size is not None:
        svg = set_size(svg, *size)
    if color is not None:
        if isinstance(color, str):
            # set_fill decomposes CSS rgba() strings into hex + fill-opacity,
            # which QSvgRenderer requires.
            svg = set_fill(svg, color)
        else:
            resolved = _color_to_svg_fill(color)
            if resolved is not None:
                svg = set_fill(svg, resolved[0], opacity=resolved[1])
    if rotate:
        svg = set_rotation(svg, rotate)
    return svg
