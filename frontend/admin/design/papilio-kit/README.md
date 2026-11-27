# Papilio Downloader design kit

Open [the preview](index.html) from a static server to inspect and download the
assets. The kit can be previewed without starting the admin application.

| Folder | Contents |
| --- | --- |
| `mark/` | The banner-derived Papilio mark in `wings/`, plus two early studies. |
| `icons/` | 20 two-tone SVGs and a themeable 24 × 24 symbol sprite. |
| `favicon/` | SVG, ICO (16, 32, 48 px) and PNG (180, 192, 512 px) for each mark. |
| `motion/` | Five lightweight SVG animations with static frames for reduced motion. |
| `photos/` | An 840 × 1050 editorial photograph, optimized as WebP. |

The admin header and browser tab use the `wings` assets. The logo preserves the faceted wings and download tray from the project banner. The favicon uses a simpler silhouette so it stays readable at 16 pixels.

The icon outlines follow `currentColor`. Theme the secondary fill with
`--papilio-icon-tone` and `--papilio-icon-tint`. The preview shows the
same symbols on light and dark surfaces and at 16, 24 and 32 pixels.

The motion studies illustrate stages, not progress data. Each SVG can be
previewed on its own and needs no fonts, libraries or network requests. The
preview's pause control works when the page is served from the same origin as
the SVGs.

To preview from this directory:

```sh
python3 -m http.server 5180 --bind 127.0.0.1
```
