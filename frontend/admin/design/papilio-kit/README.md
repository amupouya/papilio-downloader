# Papilio Downloader design kit

Open [the preview](index.html) from a static server to inspect and download the
assets. The kit is self-contained. The admin application does not import it.

| Folder | Contents |
| --- | --- |
| `mark/` | Three Papilio mark studies, each with dark and inverse artwork. |
| `icons/` | 20 [Lucide SVGs](icons/SOURCES.md) and a `currentColor` symbol sprite. |
| `favicon/` | Each study includes SVG, ICO (16, 32, 48 px) and PNG (180, 192, 512 px). |
| `motion/` | Five lightweight SVG animations with static frames for reduced motion. |
| `photos/` | An 840 × 1050 editorial photograph, optimized as WebP. |

The motion studies illustrate stages, not progress data. Each SVG can be
previewed on its own and needs no fonts, libraries or network requests. The
preview's pause control works when the page is served from the same origin as
the SVGs.

To preview from this directory:

```sh
python3 -m http.server 5180 --bind 127.0.0.1
```
