# bec_material_icons

Google [Material Symbols](https://fonts.google.com/icons) as palette-aware `QIcon`s/`QPixmap`s
for Qt applications built on [qtpy](https://github.com/spyder-ide/qtpy).

The outlined (3479 icons) and filled (2253 icons) Material Symbols sets are bundled as SVG
sources and rendered through a custom `QIconEngine`. Icons without an explicit color follow the
current application palette, including the disabled and selected text colors, so they adapt to
theme changes automatically. Pixmaps are rendered for the device pixel ratio of the application,
so they stay sharp on HiDPI screens. The package has no dependency on any theming framework; it works in any Qt
application (`bec_qthemes` builds on it, but is not required).

## Installation

```bash
pip install bec_material_icons
```

Requires Python ≥ 3.11, qtpy, and any Qt binding supported by qtpy (PySide6, PyQt6, ...).

## Usage

```python
from bec_material_icons import material_icon

# QPixmap (default) — e.g. for QLabel
label.setPixmap(material_icon("palette", size=(32, 32), color="#3b82f6"))

# QIcon — resizes cleanly, follows the palette on theme changes
button.setIcon(material_icon("home", convert_to_pixmap=False))

# Filled variant, rotation
icon = material_icon("refresh", filled=True, rotate=90, convert_to_pixmap=False)
```

### API

| Function | Description |
| --- | --- |
| `material_icon(name, size=None, color=None, rotate=0, mode=None, filled=False, convert_to_pixmap=True)` | Render an icon as `QPixmap` (default) or `QIcon`. |
| `material_icon_svg(name, size=None, color=None, rotate=0, filled=False)` | Return the SVG source with color/size/rotation applied (e.g. for `url(...)` references in Qt stylesheets). |
| `icon_names(filled=False)` | Sorted list of all bundled icon names. |
| `icon_source(name, filled=False)` | Raw bundled SVG source of an icon. |
| `SvgIconEngine` | The palette-aware `QIconEngine` used under the hood. |
| `icon_from_engine(engine)` | Wrap an engine in a `QIcon` that is safe to keep in reference cycles. Always use this instead of `QIcon(engine)`. |
| `clear_icon_cache()` | Drop the in-memory icon tables. |

`color` accepts a hex/named color string, an RGB(A) sequence, a `QColor`, or a
`{"dark": ..., "light": ...}` mapping that follows the palette. When omitted, the icon is colored
from the application palette at paint time. A callable that returns one of these is called at every
paint of a `QIcon`, so an icon can follow the colors of an application theme. An explicitly colored
icon keeps its color but fades when disabled. Filled icons fall back to the outlined variant when no filled version exists.

## Updating the bundled icons

`tools/update_icons.py` regenerates the JSON bundles from a checkout of
[google/material-design-icons](https://github.com/google/material-design-icons):

```bash
git clone --depth 1 https://github.com/google/material-design-icons ../material-design-icons
python tools/update_icons.py ../material-design-icons
```

## Development

```bash
pip install -e .[dev]
python -m pytest --random-order tests/
```

## License

The code is BSD 3-Clause (see [LICENSE](LICENSE)). The bundled icon artwork is Google's
[Material Symbols](https://fonts.google.com/icons), licensed under Apache 2.0 (see
[LICENSE-ICONS.txt](LICENSE-ICONS.txt) and [NOTICE](NOTICE) for the few icons that are not from
Google).
