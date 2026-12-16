import importlib.util
import json
from pathlib import Path

import pytest
from qtpy.QtCore import QRect, QSize
from qtpy.QtGui import QColor, QGuiApplication, QIcon, QImage, QPainter, QPalette, QPixmap
from qtpy.QtSvg import QSvgRenderer

from bec_material_icons import (
    SvgIconEngine,
    icon_names,
    icon_source,
    material_icon,
    material_icon_svg,
)
from bec_material_icons._svg import set_fill, set_rotation, set_size


def test_icon_names_bundled():
    outlined = icon_names()
    filled = icon_names(filled=True)
    assert len(outlined) > 3000
    assert len(filled) > 2000
    assert "home" in outlined
    assert set(filled) <= set(outlined)


def test_icon_source_returns_svg():
    svg = icon_source("home")
    assert svg.startswith("<svg")
    assert "</svg>" in svg


def test_icon_source_filled_falls_back_to_outlined():
    outlined_only = sorted(set(icon_names()) - set(icon_names(filled=True)))
    assert outlined_only, "expected some icons without a filled variant"
    name = outlined_only[0]
    assert icon_source(name, filled=True) == icon_source(name)


def test_icon_source_unknown_name_raises_keyerror():
    with pytest.raises(KeyError, match="Unknown material icon"):
        icon_source("definitely_not_an_icon_9999")


def test_set_fill_overrides_existing_fill():
    svg = '<svg fill="#000000"><path d="M0 0"/></svg>'
    assert 'fill="#ff0000"' in set_fill(svg, "#ff0000")
    svg_no_fill = '<svg viewBox="0 0 24 24"><path d="M0 0"/></svg>'
    assert 'fill="#ff0000"' in set_fill(svg_no_fill, "#ff0000")


def test_set_size_sets_width_and_height():
    svg = '<svg height="48" viewBox="0 -960 960 960" width="48"><path d="M0 0"/></svg>'
    result = set_size(svg, 24, 32)
    assert 'width="24"' in result
    assert 'height="32"' in result


def test_set_rotation_wraps_in_group_around_viewbox_center():
    svg = '<svg viewBox="0 -960 960 960"><path d="M0 0"/></svg>'
    result = set_rotation(svg, 90)
    assert '<g transform="rotate(90, 480, -480)">' in result
    assert result.count("</g>") == 1
    assert set_rotation(svg, 0) == svg
    assert set_rotation(svg, 360) == svg


def test_material_icon_returns_pixmap_by_default(qtbot):
    pixmap = material_icon("home", size=(24, 24))
    assert isinstance(pixmap, QPixmap)
    assert pixmap.width() == 24
    assert not pixmap.isNull()


def test_material_icon_returns_qicon(qtbot):
    icon = material_icon("home", convert_to_pixmap=False)
    assert isinstance(icon, QIcon)
    assert not icon.pixmap(16, 16).isNull()


def test_material_icon_color_variants(qtbot):
    for color in ("#ff0000", (255, 0, 0), (255, 0, 0, 128), QColor("red")):
        pixmap = material_icon("home", size=(16, 16), color=color)
        assert not pixmap.isNull()


def test_material_icon_rectangular_size_becomes_square(qtbot):
    pixmap = material_icon("home", size=(32, 16))
    assert pixmap.width() == 16
    assert pixmap.height() == 16


def test_material_icon_svg_applies_transformations():
    svg = material_icon_svg("home", size=(20, 20), color="#123456", rotate=45)
    assert 'width="20"' in svg
    assert 'fill="#123456"' in svg
    assert "rotate(45" in svg


def test_material_icon_svg_passes_css_color_through():
    # CSS rgba() must be decomposed: QSvgRenderer cannot parse rgba() fills
    svg = material_icon_svg("home", color="rgba(1, 2, 3, 0.5)")
    assert 'fill="#010203"' in svg
    assert 'fill-opacity="0.500"' in svg


def test_engine_clone_preserves_color(qtbot):
    engine = SvgIconEngine(icon_source("home"), color="#00ff00")
    clone = engine.clone()
    assert clone.color == "#00ff00"


def test_custom_icons_present_in_bundle():
    # Hand-added icons used by bec_widgets; must survive bundle regeneration
    for name in ("fft", "log_scale", "vim"):
        assert name in icon_names(), f"custom icon {name!r} missing from bundle"


def test_set_fill_recolors_stroke_styles():
    svg = '<svg><path style="stroke: #000000; fill:none" d="M0 0"/></svg>'
    result = set_fill(svg, "#ff0000")
    assert "stroke: #ff0000;" in result


def test_set_fill_decomposes_css_rgba():
    svg = '<svg fill="#000"><path d="M0 0"/></svg>'
    result = set_fill(svg, "rgba(255, 0, 0, 0.5)")
    assert 'fill="#ff0000"' in result
    assert 'fill-opacity="0.500"' in result
    result_pct = set_fill(svg, "rgba(255, 0, 0, 50%)")
    assert 'fill-opacity="0.500"' in result_pct


def test_set_fill_explicit_opacity():
    svg = '<svg fill="#000"><path d="M0 0"/></svg>'
    result = set_fill(svg, "#00ff00", opacity=0.25)
    assert 'fill="#00ff00"' in result
    assert 'fill-opacity="0.250"' in result


def test_material_icon_alpha_color_renders_nontransparent(qtbot):
    from qtpy.QtGui import QColor

    pixmap = material_icon("home", size=(24, 24), color=(255, 0, 0, 128))
    image = pixmap.toImage()
    has_red = any(
        QColor(image.pixel(x, y)).red() > 100
        for x in range(0, 24, 2)
        for y in range(0, 24, 2)
        if image.pixelColor(x, y).alpha() > 0
    )
    assert has_red, "alpha-colored icon rendered without visible fill color"


def test_rotation_center_fallback_uses_width_height():
    svg = '<svg height="48" width="48"><path d="M0 0"/></svg>'
    result = set_rotation(svg, 90)
    assert '<g transform="rotate(90, 24, 24)">' in result


def test_pixmap_is_rendered_for_the_device_pixel_ratio(qtbot, monkeypatch):
    monkeypatch.setattr("bec_material_icons._device_pixel_ratio", lambda: 2.0)
    pixmap = material_icon("home", size=(24, 24))
    assert pixmap.width() == 48
    assert pixmap.devicePixelRatio() == 2.0
    assert pixmap.deviceIndependentSize().width() == 24


def test_paint_keeps_aspect_ratio_in_wide_rects(qtbot):
    engine = SvgIconEngine('<svg viewBox="0 0 10 10"><path d="M0 0H10V10H0Z"/></svg>', "#ff0000")
    image = QImage(60, 20, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(0)
    painter = QPainter(image)
    engine.paint(painter, QRect(0, 0, 60, 20), QIcon.Mode.Normal, QIcon.State.Off)
    painter.end()
    assert image.pixelColor(30, 10).alpha() == 255  # glyph centered
    assert image.pixelColor(5, 10).alpha() == 0  # not stretched to the full width


def _colors(image) -> set[str]:
    return {
        image.pixelColor(x, y).name()
        for x in range(image.width())
        for y in range(image.height())
        if image.pixelColor(x, y).alpha() > 200
    }


def test_explicit_color_fades_when_disabled(qtbot):
    icon = material_icon("home", color="#ff0000", convert_to_pixmap=False)
    normal = icon.pixmap(QSize(24, 24), QIcon.Mode.Normal).toImage()
    disabled = icon.pixmap(QSize(24, 24), QIcon.Mode.Disabled).toImage()
    alpha = [
        disabled.pixelColor(x, y).alpha() for x in range(24) for y in range(24)
    ]  # no fully opaque pixel left
    assert "#ff0000" in _colors(normal)
    assert max(alpha) < 150


def test_selected_mode_uses_highlighted_text(qapp, qtbot):
    palette = QGuiApplication.palette()
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#00ff00"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#0000ff"))
    QGuiApplication.setPalette(palette)
    try:
        icon = material_icon("home", convert_to_pixmap=False)
        assert "#00ff00" in _colors(icon.pixmap(QSize(24, 24), QIcon.Mode.Selected).toImage())
        assert "#0000ff" in _colors(icon.pixmap(QSize(24, 24), QIcon.Mode.Normal).toImage())
    finally:
        QGuiApplication.setPalette(QPalette())


def test_light_dark_mapping_follows_palette(qapp, qtbot):
    colors = {"dark": "#ff0000", "light": "#00ff00"}
    palette = QGuiApplication.palette()
    try:
        palette.setColor(QPalette.ColorRole.Window, QColor("#101010"))
        QGuiApplication.setPalette(palette)
        assert "#ff0000" in _colors(material_icon("home", (24, 24), colors).toImage())
        palette.setColor(QPalette.ColorRole.Window, QColor("#f0f0f0"))
        QGuiApplication.setPalette(palette)
        assert "#00ff00" in _colors(material_icon("home", (24, 24), colors).toImage())
    finally:
        QGuiApplication.setPalette(QPalette())


def test_size_and_color_accept_lists(qtbot):
    pixmap = material_icon("home", size=[24, 24], color=[255, 0, 0])
    assert pixmap.width() == 24
    assert "#ff0000" in _colors(pixmap.toImage())


def test_every_bundled_icon_renders(qtbot):
    """No bundled source may render blank or fail to take the requested color."""
    from bec_material_icons._svg import set_fill

    for filled in (False, True):
        for name in icon_names(filled=filled):
            svg = set_fill(icon_source(name, filled=filled), "#ff0000")
            renderer = QSvgRenderer(svg.encode("utf-8"))
            assert renderer.isValid(), name
            image = QImage(24, 24, QImage.Format.Format_ARGB32_Premultiplied)
            image.fill(0)
            painter = QPainter(image)
            renderer.render(painter)
            painter.end()
            assert any(
                image.pixelColor(x, y).alpha() for x in range(0, 24) for y in range(0, 24)
            ), name


def test_actual_size_matches_the_pixmap(qtbot):
    icon = material_icon("home", convert_to_pixmap=False)
    assert icon.actualSize(QSize(32, 16)) == QSize(16, 16)
    assert icon.pixmap(QSize(32, 16)).size() == QSize(16, 16)


def test_empty_size_gives_an_empty_pixmap_without_painting(qtbot, capfd):
    assert material_icon("home", size=(0, 0)).isNull()
    assert "Painter not active" not in capfd.readouterr().err


def _load_update_tool():
    path = Path(__file__).parent.parent / "tools" / "update_icons.py"
    spec = importlib.util.spec_from_file_location("update_icons", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_update_tool_keeps_custom_icons_unless_pruned(tmp_path):
    tool = _load_update_tool()
    bundle = tmp_path / "bundle.json"
    bundle.write_text(json.dumps({"fft": "<svg/>", "home": "<svg old/>"}))

    tool.update_bundle(bundle, {"home": "<svg new/>"}, prune=False)
    assert json.loads(bundle.read_text()) == {"fft": "<svg/>", "home": "<svg new/>"}

    tool.update_bundle(bundle, {"home": "<svg new/>"}, prune=True)
    assert json.loads(bundle.read_text()) == {"home": "<svg new/>"}


def test_update_tool_collects_the_bundled_variant_only(tmp_path):
    tool = _load_update_tool()
    icon_dir = tmp_path / "home" / "materialsymbolsrounded"
    icon_dir.mkdir(parents=True)
    (icon_dir / "home_wght500_48px.svg").write_text("<svg outlined/>")
    (icon_dir / "home_wght500fill1_48px.svg").write_text("<svg filled/>")
    assert tool.collect_icons(tmp_path, tool.OUTLINED_FILENAME) == {"home": "<svg outlined/>"}
    assert tool.collect_icons(tmp_path, tool.FILLED_FILENAME) == {"home": "<svg filled/>"}


def test_callable_color_is_looked_up_at_every_paint(qtbot):
    current = {"color": "#ff0000"}
    icon = material_icon("home", color=lambda: current["color"], convert_to_pixmap=False)
    assert "#ff0000" in _colors(icon.pixmap(QSize(24, 24)).toImage())
    current["color"] = "#0000ff"
    assert "#0000ff" in _colors(icon.pixmap(QSize(24, 24)).toImage())


@pytest.mark.parametrize("missing", [None, QColor()])
def test_callable_without_a_color_falls_back_to_the_palette(qtbot, missing):
    icon = material_icon("home", color=lambda: missing, convert_to_pixmap=False)
    text = QGuiApplication.palette().text().color().name()
    assert _colors(icon.pixmap(QSize(24, 24)).toImage()) == {text}


def test_detached_icon_keeps_its_callable_color(qtbot):
    current = {"color": "#ff0000"}
    icon = material_icon("home", color=lambda: current["color"], convert_to_pixmap=False)
    detached = QIcon(icon)
    detached.setIsMask(True)  # a write on a shared icon clones the engine
    current["color"] = "#0000ff"
    assert "#0000ff" in _colors(detached.pixmap(QSize(24, 24)).toImage())


def test_svg_and_pixmap_accept_a_callable_color(qtbot):
    assert 'fill="#00ff00"' in material_icon_svg("home", color=lambda: "#00ff00")
    assert "#00ff00" in _colors(
        material_icon("home", size=(24, 24), color=lambda: "#00ff00").toImage()
    )
