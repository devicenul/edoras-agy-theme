# Edoras — Meduseld

A paired **Light & Dark** Antigravity UI theme set at Edoras and the Golden Hall of Meduseld in Rohan — warm sunlit parchment, meadow-gold ochre, and deep timber ink by day, moonlit alpine indigo-slate, hearth-gold amber, and crisp frost-blue by night, backed by photorealistic animated SVG wallpapers.

| Light Mode | Dark Mode |
| :---: | :---: |
| ![Edoras — Meduseld (Light)](docs/preview-light.jpg) | ![Edoras — Meduseld (Dark)](docs/preview-dark.jpg) |

*Static previews — inside Antigravity, golden grass waves ripple across the hills and Rohan banners flutter by day, while gate braziers flicker and Meduseld's hearth-fire breathes softly beneath alpine stars by night.*

## What's Inside

- **Light Mode (`edoras-light`)** — Warm sunlit parchment (`#f3ede0`), roasted oak timber ink (`#241e16`), burnished ochre-gold primary (`#7a4b10`), golden-bronze inline code (`#633f0d`), and deep Rohan meadow-green links (`#1f573d`).
  - Soft fractal-noise alpine clouds drifting behind the snow-dusted White Mountains, with subtle cloud shadows sweeping across the plains.
  - Rippling golden grass wind-waves across the hillside and soft S-curve chimney smoke rising from Meduseld's roof vent.
  - Fluttering green-and-gold Rohan banners near Meduseld and the palisade gates, distant horse-rider silhouettes trotting along the winding road, and high gliding mountain hawks (Home view; calmer profile on Chat).
- **Dark Mode (`edoras-dark`)** — Deep alpine indigo-slate (`#0d121b`), starlight silver text (`#e8edf5`), hearth-gold amber primary (`#e89c38`), warm thatch-gold inline code (`#f2d084`), and crisp frost-blue links (`#82c0f0`).
  - Warm golden firelight breathing from Meduseld's arched timber doors, eaves, side windows, and village cottages.
  - Asynchronously flickering fire braziers flanking the palisade gates with soft radial halos.
  - Crisp twinkling alpine stars, a faint moonlit mist ribbon drifting across the snow peaks and valley floor, and a rare faint shooting star above the White Mountains (Home view).

All 73 color pairs per theme pass WCAG 2.1 contrast checks automatically (`>= 4.5:1`), all four SVGs stay well under `400 KiB` (zero JS), and `@media (prefers-reduced-motion: reduce)` pauses every animation cleanly.

## How to Install

### Option 1: From a Release Zip (Easiest)

1. Download `edoras-theme.zip` from the [Releases](https://github.com/devicenul/edoras-agy-theme/releases) page — or grab the full Middle-earth collection in one install with the [Middle-earth Theme Bundle (`devicenul/lotr-agy-theme`)](https://github.com/devicenul/lotr-agy-theme).
2. Unzip it into your Antigravity plugins folder so you end up with:
   ```text
   ~/.gemini/config/plugins/edoras-theme/
     plugin.json
     README.md
     themes/
       edoras-light.json
       edoras-dark.json
     assets/
       edoras-light-home.svg
       edoras-light-chat.svg
       edoras-dark-home.svg
       edoras-dark-chat.svg
   ```

### Option 2: Straight from This Repo

```bash
git clone https://github.com/devicenul/edoras-agy-theme.git
mkdir -p ~/.gemini/config/plugins/edoras-theme
cp -r edoras-agy-theme/{plugin.json,README.md,themes,assets} ~/.gemini/config/plugins/edoras-theme/
```

## Applying & Reverting

- **Apply:** Open **Plugins** in Antigravity, enable **Edoras — Meduseld**, and click **Apply** on the theme card (or pick **Edoras — Meduseld** under **Settings > Appearance > Preset**). Open **New chat** (Home) or any conversation to preview both Light and Dark scenes.
- **Revert:** Switch back to `Default` under **Settings > Appearance > Preset**, or disable/delete `~/.gemini/config/plugins/edoras-theme/`.

## Tweaking & Rebuilding

Built deterministically with stdlib Python 3:

```bash
python3 -B tools/generate.py
```

Regenerates both theme JSONs and all four animated SVGs while enforcing WCAG contrast, XML well-formedness, and the `<= 400 KiB` SVG budget (identical to [CI](.github/workflows/build.yml)).
