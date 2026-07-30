"""Regenerate the bundled Material Symbols JSON files.

Reads SVGs from a local checkout of https://github.com/google/material-design-icons
(the ``symbols/web`` tree) and updates the outlined and filled bundles in
``bec_material_icons/data/``.

Icons present in the current bundles but absent upstream (hand-added custom
icons such as ``fft``, ``log_scale``, ``vim``, plus legacy entries Google may
have dropped) are PRESERVED by default; pass ``--prune`` to remove them.

Usage:
    git clone --depth 1 https://github.com/google/material-design-icons <checkout>
    python tools/update_icons.py <checkout> [--prune]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "bec_material_icons" / "data"

# Material Symbols variant bundled: rounded style, weight 500, 48px optical size.
OUTLINED_FILENAME = "{name}_wght500_48px.svg"
FILLED_FILENAME = "{name}_wght500fill1_48px.svg"


def collect_icons(symbols_web_dir: Path, filename_template: str) -> dict[str, str]:
    """Collect ``{icon_name: svg_source}`` for one variant from symbols/web."""
    icons: dict[str, str] = {}
    for icon_dir in sorted(p for p in symbols_web_dir.iterdir() if p.is_dir()):
        name = icon_dir.name
        target = filename_template.format(name=name)
        for svg_path in icon_dir.rglob(target):
            icons[name] = svg_path.read_text(encoding="utf-8")
            break
    return icons


def update_bundle(output: Path, upstream: dict[str, str], prune: bool) -> None:
    """Merge upstream icons into an existing bundle and report the changes."""
    existing: dict[str, str] = {}
    if output.is_file():
        existing = json.loads(output.read_text(encoding="utf-8"))

    added = sorted(set(upstream) - set(existing))
    preserved = sorted(set(existing) - set(upstream))
    changed = sum(1 for name in set(upstream) & set(existing) if upstream[name] != existing[name])

    merged = dict(existing)
    merged.update(upstream)
    if prune:
        merged = {name: svg for name, svg in merged.items() if name in upstream}

    output.write_text(json.dumps(merged, indent=2, sort_keys=True), encoding="utf-8")
    print(f"{output.name}: {len(merged)} icons ({len(added)} added, {changed} updated)")
    if preserved:
        action = "PRUNED" if prune else "preserved (absent upstream)"
        print(f"  {action}: {', '.join(preserved[:20])}{' …' if len(preserved) > 20 else ''}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "checkout", type=Path, help="Path to a google/material-design-icons checkout"
    )
    parser.add_argument(
        "--prune",
        action="store_true",
        help="Remove bundled icons that no longer exist upstream (drops custom icons!)",
    )
    args = parser.parse_args()

    symbols_web = args.checkout / "symbols" / "web"
    if not symbols_web.is_dir():
        print(f"error: {symbols_web} not found — is this a material-design-icons checkout?")
        return 1

    for output, template in (
        ("material_icons.json", OUTLINED_FILENAME),
        ("material_icons_filled.json", FILLED_FILENAME),
    ):
        upstream = collect_icons(symbols_web, template)
        if not upstream:
            print(f"error: no icons matched {template!r} under {symbols_web}")
            return 1
        update_bundle(DATA_DIR / output, upstream, prune=args.prune)
    return 0


if __name__ == "__main__":
    sys.exit(main())
