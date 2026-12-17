# CHANGELOG


## v0.2.0 (2026-12-17)

### Features

- **icons**: Accept a callable color that is looked up at every paint
  ([`3d4568d`](https://github.com/bec-project/bec_material_icons/commit/3d4568d830cd5a89deae4db54aba4ced475348f3))

- **icons**: Export the IconColor type
  ([`819dca9`](https://github.com/bec-project/bec_material_icons/commit/819dca9f7a032f680ade4485eb3939ff27daefc4))


## v0.1.0 (2026-12-04)

### Bug Fixes

- Accept lists for icon size and color
  ([`1b59799`](https://github.com/bec-project/bec_material_icons/commit/1b597992eccaf86acb8a0152c803f0da4c791fcd))

- **engine**: Do not paint into empty pixmaps
  ([`82d8852`](https://github.com/bec-project/bec_material_icons/commit/82d8852ce1bb6357b0d0caf93cf266ef5f549aeb))

- **engine**: Fade explicitly colored icons when disabled
  ([`cef2887`](https://github.com/bec-project/bec_material_icons/commit/cef288735e5c9b8b5529df0372a38a52fc861c18))

- **engine**: Keep the glyph square in wide paint rectangles
  ([`690ded2`](https://github.com/bec-project/bec_material_icons/commit/690ded26b198d766b684171d524b39a6cf2a5576))

- **engine**: Render pixmaps sharply on HiDPI screens
  ([`ad3d0b2`](https://github.com/bec-project/bec_material_icons/commit/ad3d0b28f2268a4f0fb070e08f99b77fcc16a215))

- **engine**: Report the square size icons are really drawn at
  ([`70495f2`](https://github.com/bec-project/bec_material_icons/commit/70495f2c48763260676f7bf8bead208612752187))

- **engine**: Resolve light and dark color mappings against the palette
  ([`760008b`](https://github.com/bec-project/bec_material_icons/commit/760008b83ff3ba2b4c57836fa0644a468f3fd076))

- **engine**: Use the highlighted text color for selected icons
  ([`a6c5aca`](https://github.com/bec-project/bec_material_icons/commit/a6c5acac014cf6d4c2b7a139a118d5dd47f6649c))

### Continuous Integration

- Add the release workflow and semantic release settings
  ([`a653092`](https://github.com/bec-project/bec_material_icons/commit/a653092db9799c5828a6dccae63d4b109b31b193))

- Run formatting checks and tests on GitHub
  ([`4dc118f`](https://github.com/bec-project/bec_material_icons/commit/4dc118fd0a16727e1dd484c1445d1d564ef06b23))

### Documentation

- Describe HiDPI rendering, icon modes and color options
  ([`13e1f73`](https://github.com/bec-project/bec_material_icons/commit/13e1f738dfb07fe7c3ca5539c52101586d4c5437))

### Features

- Extract Material Symbols icon toolkit from bec_qthemes
  ([`d082b48`](https://github.com/bec-project/bec_material_icons/commit/d082b4878d5924b2f4941f0b6bbe5f37d74904e6))

### Performance Improvements

- **engine**: Reuse the SVG renderer across repaints
  ([`50abdd2`](https://github.com/bec-project/bec_material_icons/commit/50abdd28291c175e9ff23ae8e2ad48a20a7fb09a))

### Testing

- Check the bundle contract and the update tool
  ([`1552c11`](https://github.com/bec-project/bec_material_icons/commit/1552c11d368165c054c943f509c24feb4390a5f0))

- Render every bundled icon
  ([`8c5ea58`](https://github.com/bec-project/bec_material_icons/commit/8c5ea58c34ffc17be7e2209374c78176c9275849))
