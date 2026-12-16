"""QIconEngine rendering Material Symbols SVG sources with palette-aware colors."""

from __future__ import annotations

import ctypes
from collections.abc import Sequence

from qtpy.compat import isalive
from qtpy.QtCore import QPoint, QRect, QRectF, QSize, Qt
from qtpy.QtGui import (
    QColor,
    QGuiApplication,
    QIcon,
    QIconEngine,
    QImage,
    QPainter,
    QPalette,
    QPixmap,
)
from qtpy.QtSvg import QSvgRenderer

from bec_material_icons._svg import set_fill

# Opacity applied to an explicitly colored icon in QIcon.Mode.Disabled.
DISABLED_OPACITY = 0.4


def icon_from_engine(engine: QIconEngine) -> QIcon:
    """Create a QIcon from a Python icon engine that is safe to keep in reference cycles.

    ``QIcon(engine)`` makes the engine a shiboken child of that particular Python ``QIcon``
    wrapper, while the C++ ``QIcon`` owns the engine and deletes it with the last icon copy.
    If the wrapper and its engine end up in cyclic garbage (e.g. an icon cached on a widget
    that is collected by the GC), the collector may clear the engine first. Shiboken then
    detaches it from its parent and hands its ownership back to Python, so the C++ engine is
    deleted while the ``QIcon`` still points to it, and destroying the ``QIcon`` afterwards
    crashes the interpreter (segfault in the ``QIcon`` destructor).

    Returning a copy and dropping the wrapper created with the engine right away leaves the
    engine to the C++ side only: shiboken keeps the Python engine alive, outside the GC's view,
    until the last ``QIcon`` sharing it deletes the engine.

    Args:
        engine: The engine to wrap. It must not be used directly afterwards.

    Returns:
        An icon that renders through ``engine``.
    """
    owner = QIcon(engine)
    icon = QIcon(owner)
    del owner  # releases the parent/child link; the engine now lives as long as the C++ icons
    return icon


# Engines returned from ``clone()`` that Qt owns but whose Python wrapper is still alive. The
# list is never freed, not even when this module is torn down at interpreter exit: dropping it
# then would delete engines that QIcons destroyed later still point to.
_CPP_OWNED_ENGINES: list[QIconEngine] = []
ctypes.pythonapi.Py_IncRef(ctypes.py_object(_CPP_OWNED_ENGINES))


def _hand_over_to_cpp(engine: QIconEngine) -> QIconEngine:
    """Keep a Python engine alive until Qt deletes it.

    ``QIconEngine.clone()`` is called by Qt, which takes ownership of the returned engine
    (``QIcon::detach()`` stores it in a new private icon). PySide does not transfer ownership of
    a virtual's return value, so the engine would be deleted as soon as Python drops its last
    reference, leaving Qt with a dangling pointer: ``addPixmap``/``addFile``/``setIsMask`` on a
    shared icon then segfault. Holding a reference here keeps the engine alive; when Qt deletes
    it, shiboken invalidates the wrapper, and invalid wrappers are pruned on the next call.

    Args:
        engine: A freshly created engine that is about to be returned to Qt.

    Returns:
        ``engine``.
    """
    _CPP_OWNED_ENGINES[:] = [e for e in _CPP_OWNED_ENGINES if isalive(e)]
    _CPP_OWNED_ENGINES.append(engine)
    return engine


def _palette_is_dark(palette: QPalette) -> bool:
    return palette.color(QPalette.ColorRole.Window).lightness() < 128


def _to_qcolor(color) -> QColor | None:
    """Normalize a user-provided color to a QColor; None means "use the palette".

    Supported inputs: hex/named color strings, RGB(A) sequences, QColor, and a
    ``{"dark": ..., "light": ...}`` mapping resolved against the current palette, or a
    callable that returns any of these.
    """
    if callable(color):
        color = color()
    if color is None:
        return None
    if isinstance(color, dict):
        key = "dark" if _palette_is_dark(QGuiApplication.palette()) else "light"
        return _to_qcolor(color.get(key))
    if isinstance(color, QColor):
        qcolor = color
    elif isinstance(color, str):
        qcolor = QColor(color)
    elif isinstance(color, Sequence):
        qcolor = QColor(*color)
    else:
        raise TypeError(f"Unsupported icon color type: {type(color)!r}")
    return qcolor if qcolor.isValid() else None


def _color_to_svg_fill(color) -> tuple[str, float | None] | None:
    """Normalize a user-provided color to ``(fill, opacity)`` for SVG use.

    The fill is always a QSvgRenderer-safe hex string; translucency is returned
    separately as a fill-opacity value (QtSvg cannot parse CSS ``rgba()``).
    """
    qcolor = _to_qcolor(color)
    if qcolor is None:
        return None
    opacity = None if qcolor.alpha() == 255 else round(qcolor.alphaF(), 3)
    return qcolor.name(), opacity


class SvgIconEngine(QIconEngine):
    """Render an SVG source, coloring it from an override or the current palette.

    With no explicit color the engine samples the application palette at paint
    time, so icons automatically follow theme changes: the disabled text color for
    ``QIcon.Mode.Disabled`` and the highlighted text color for ``QIcon.Mode.Selected``.
    An explicitly colored icon keeps its color but fades when disabled.
    A callable color is called at every paint, so the icon can follow any color source. The
    engine keeps the callable alive for as long as an icon uses it.
    """

    def __init__(self, svg_source: str, color=None) -> None:
        super().__init__()
        self._svg_source = svg_source
        self.color = color
        self._renderer_key: tuple[str, float | None] | None = None
        self._renderer: QSvgRenderer | None = None

    def _resolve_fill(self, mode: QIcon.Mode) -> tuple[str, float | None]:
        resolved = _color_to_svg_fill(self.color)
        if resolved is not None:
            if mode != QIcon.Mode.Disabled:
                return resolved
            fill, opacity = resolved
            return fill, round((1.0 if opacity is None else opacity) * DISABLED_OPACITY, 3)
        palette = QGuiApplication.palette()
        if mode == QIcon.Mode.Disabled:
            qcolor = palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text)
        elif mode == QIcon.Mode.Selected:
            qcolor = palette.highlightedText().color()
        else:
            qcolor = palette.text().color()
        return _color_to_svg_fill(qcolor) or ("#000000", None)

    def _renderer_for(self, fill: str, opacity: float | None) -> QSvgRenderer:
        """Return a renderer for the given color, reusing the last one across repaints."""
        key = (fill, opacity)
        if self._renderer is None or self._renderer_key != key:
            svg = set_fill(self._svg_source, fill, opacity=opacity)
            self._renderer = QSvgRenderer(svg.encode("utf-8"))
            self._renderer_key = key
        return self._renderer

    def paint(self, painter: QPainter, rect: QRect, mode: QIcon.Mode, state: QIcon.State) -> None:
        renderer = self._renderer_for(*self._resolve_fill(mode))
        # QIcon::paint hands over the full target rect: keep the glyph square and centered.
        side = min(rect.width(), rect.height())
        target = QRectF(0, 0, side, side)
        target.moveCenter(QRectF(rect).center())
        renderer.render(painter, target)

    def clone(self) -> QIconEngine:
        """Return a copy of this engine owned by Qt, used when a shared QIcon detaches."""
        return _hand_over_to_cpp(self._copy())

    def _copy(self) -> "SvgIconEngine":
        """Return an independent engine that paints the same icon."""
        return SvgIconEngine(self._svg_source, self.color)

    def actualSize(self, size: QSize, mode: QIcon.Mode, state: QIcon.State) -> QSize:  # noqa: N802
        side = min(size.width(), size.height())
        return QSize(side, side)

    def pixmap(self, size: QSize, mode: QIcon.Mode, state: QIcon.State) -> QPixmap:
        side = min(size.width(), size.height())
        if side <= 0:
            return QPixmap()
        square = QSize(side, side)
        image = QImage(square, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        self.paint(painter, QRect(QPoint(0, 0), square), mode, state)
        painter.end()
        return QPixmap.fromImage(image, Qt.ImageConversionFlag.NoFormatConversion)
