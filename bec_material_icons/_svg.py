"""String-level transformations of SVG icon sources (color, size, rotation)."""

from __future__ import annotations

import re

_FILL_RE = re.compile(r'fill="[^"]*"')
_FILL_OPACITY_RE = re.compile(r'fill-opacity="[^"]*"')
_STROKE_STYLE_RE = re.compile(r"stroke:\s*[^;]+;")
_WIDTH_RE = re.compile(r'(<svg[^>]*?)\swidth="[^"]*"')
_HEIGHT_RE = re.compile(r'(<svg[^>]*?)\sheight="[^"]*"')
_VIEWBOX_RE = re.compile(r'viewBox="([^"]+)"')
_SVG_OPEN_RE = re.compile(r"<svg\b")
_CSS_RGBA_RE = re.compile(
    r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([0-9.]+)\s*(%?)\s*)?\)"
)


def _normalize_color(color: str) -> tuple[str, float | None]:
    """Split a color string into an SVG-safe fill and an optional opacity.

    QSvgRenderer does not understand CSS ``rgba(...)`` fills, so those are
    decomposed into a hex color plus a ``fill-opacity`` value.
    """
    match = _CSS_RGBA_RE.fullmatch(color.strip())
    if not match:
        return color, None
    red, green, blue = (int(match.group(i)) for i in (1, 2, 3))
    hex_color = f"#{red:02x}{green:02x}{blue:02x}"
    if match.group(4) is None:
        return hex_color, None
    alpha = float(match.group(4))
    if match.group(5) == "%":
        alpha /= 100.0
    return hex_color, None if alpha >= 1.0 else alpha


def set_fill(svg: str, color: str, opacity: float | None = None) -> str:
    """Set the fill color (and optional opacity) on the SVG source.

    Also recolors ``stroke: ...;`` style declarations so stroke-based icons
    (e.g. the hand-drawn ``fft``/``log_scale`` icons) follow the theme color.

    Args:
        svg: SVG source.
        color: Color string; CSS ``rgba(...)`` is decomposed automatically.
        opacity: Explicit fill-opacity (0-1); overrides an alpha in ``color``.
    """
    fill, color_opacity = _normalize_color(color)
    if opacity is None:
        opacity = color_opacity

    match = _FILL_RE.search(svg)
    if match:
        svg = svg.replace(match.group(), f'fill="{fill}"', 1)
    else:
        svg = _SVG_OPEN_RE.sub(f'<svg fill="{fill}"', svg, count=1)

    if _STROKE_STYLE_RE.search(svg):
        svg = _STROKE_STYLE_RE.sub(f"stroke: {fill};", svg)

    opacity_match = _FILL_OPACITY_RE.search(svg)
    if opacity is not None:
        attribute = f'fill-opacity="{opacity:.3f}"'
        if opacity_match:
            svg = svg.replace(opacity_match.group(), attribute, 1)
        else:
            svg = _SVG_OPEN_RE.sub(f"<svg {attribute}", svg, count=1)
    elif opacity_match:
        svg = svg.replace(" " + opacity_match.group(), "", 1)
    return svg


def set_size(svg: str, width: int, height: int) -> str:
    """Set explicit width/height attributes on the root ``<svg>`` element."""
    if _WIDTH_RE.search(svg):
        svg = _WIDTH_RE.sub(rf'\1 width="{width}"', svg, count=1)
    else:
        svg = _SVG_OPEN_RE.sub(f'<svg width="{width}"', svg, count=1)
    if _HEIGHT_RE.search(svg):
        svg = _HEIGHT_RE.sub(rf'\1 height="{height}"', svg, count=1)
    else:
        svg = _SVG_OPEN_RE.sub(f'<svg height="{height}"', svg, count=1)
    return svg


def _viewbox_center(svg: str) -> tuple[float, float]:
    """Center of the viewBox, falling back to width/height attrs, then 24x24."""
    match = _VIEWBOX_RE.search(svg)
    if match:
        try:
            min_x, min_y, vb_width, vb_height = (float(v) for v in match.group(1).split())
            return min_x + vb_width / 2, min_y + vb_height / 2
        except ValueError:
            pass
    open_tag = svg[: svg.find(">") + 1]
    width_match = re.search(r'width="([0-9.]+)"', open_tag)
    height_match = re.search(r'height="([0-9.]+)"', open_tag)
    if width_match and height_match:
        return float(width_match.group(1)) / 2, float(height_match.group(1)) / 2
    return 12.0, 12.0


def set_rotation(svg: str, degrees: int) -> str:
    """Rotate the icon around the center of its viewBox.

    The rotation wraps the icon content in a ``<g>`` group because a ``transform``
    attribute on the root ``<svg>`` element is ignored by SVG 1.1 renderers.
    Rotating around the viewBox center (instead of a hardcoded point) keeps the
    glyph centered for the 960-unit Material Symbols grid.
    """
    if degrees % 360 == 0:
        return svg
    center_x, center_y = _viewbox_center(svg)
    open_tag_end = svg.find(">", svg.find("<svg"))
    close_tag_start = svg.rfind("</svg>")
    if open_tag_end == -1 or close_tag_start == -1:
        return svg
    group_open = f'<g transform="rotate({degrees % 360}, {center_x:g}, {center_y:g})">'
    return (
        svg[: open_tag_end + 1]
        + group_open
        + svg[open_tag_end + 1 : close_tag_start]
        + "</g>"
        + svg[close_tag_start:]
    )
