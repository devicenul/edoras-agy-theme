#!/usr/bin/env python3
"""
Deterministic stdlib-only generator for the Edoras — Meduseld (edoras-agy-theme) Antigravity theme plugin.

Outputs:
  - themes/edoras-light.json
  - themes/edoras-dark.json
  - assets/edoras-light-home.svg
  - assets/edoras-light-chat.svg
  - assets/edoras-dark-home.svg
  - assets/edoras-dark-chat.svg

Also validates WCAG 2.1 contrast ratios (73 pairs/theme), XML well-formedness,
forbidden tokens, and the <= 400 KiB SVG byte budget.
"""
import base64
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DAY = ROOT / "tools" / "source" / "edoras-day-base.jpg"
SRC_NIGHT = ROOT / "tools" / "source" / "edoras-night-base.jpg"
THEMES_DIR = ROOT / "themes"
ASSETS_DIR = ROOT / "assets"
SVG_BUDGET_BYTES = 400 * 1024  # 400 KiB soft budget (512 KiB hard cap)

THEME_LIGHT = {
    "id": "edoras-light",
    "label": "Edoras — Meduseld (Light)",
    "mode": "light",
    "seeds": {
        "background": "#f3ede0",
        "foreground": "#241e16",
        "primary": "#7a4b10",
        "primaryForeground": "#faf6ee",
        "codeForeground": "#633f0d",
        "sidebar": "#e9e0ce",
        "card": "#ece4d3",
        "homeGlow": "#c4923426",
        "border": "#382b1824",
        "cardBorder": "#382b182e",
        "link": "#1f573d",
        "success": "#1d5c37",
        "warning": "#7a4906",
        "error": "#9c2a22",
        "sidebarStrong": "#dfd4be",
        "cardStrong": "#e3d9c5",
        "borderStrong": "#2e22124a",
        "cardBorderStrong": "#2e221259",
    },
    "syntax": {
        "comment": "#5e5446",
        "punctuation": "#574d3f",
        "property": "#1e567a",
        "deleted": "#9e2c24",
        "inserted": "#1f5e39",
        "tag": "#75450c",
        "constant": "#7d460a",
        "number": "#784808",
        "string": "#215e3b",
        "attrName": "#6b4610",
        "builtin": "#185a68",
        "operator": "#664724",
        "variable": "#241e16",
        "attrValue": "#215e3b",
        "keyword": "#663878",
        "function": "#1c527a",
        "className": "#6b4610",
        "regex": "#8f2e4c",
    },
    "wallpapers": {
        "home": {
            "src": "assets/edoras-light-home.svg",
            "rendering": "auto",
            "opacity": 0.90,
        },
        "chat": {
            "src": "assets/edoras-light-chat.svg",
            "rendering": "auto",
            "opacity": 0.36,
        },
    },
}

THEME_DARK = {
    "id": "edoras-dark",
    "label": "Edoras — Meduseld (Dark)",
    "mode": "dark",
    "seeds": {
        "background": "#0d121b",
        "foreground": "#e8edf5",
        "primary": "#e89c38",
        "primaryForeground": "#170e04",
        "codeForeground": "#f2d084",
        "sidebar": "#111824",
        "card": "#151e2c",
        "homeGlow": "#e89c3828",
        "border": "#9eb6d91f",
        "cardBorder": "#9eb6d929",
        "link": "#82c0f0",
        "success": "#72cc94",
        "warning": "#f0be58",
        "error": "#f0746c",
        "sidebarStrong": "#090d14",
        "cardStrong": "#1c2638",
        "borderStrong": "#b2c8e845",
        "cardBorderStrong": "#c0d5f254",
    },
    "syntax": {
        "comment": "#899ab2",
        "punctuation": "#a2b1c7",
        "property": "#82c0f0",
        "deleted": "#f0746c",
        "inserted": "#72cc94",
        "tag": "#e89c38",
        "constant": "#f0be58",
        "number": "#f2a860",
        "string": "#8ad4a4",
        "attrName": "#edd088",
        "builtin": "#78cad8",
        "operator": "#d8a872",
        "variable": "#e8edf5",
        "attrValue": "#8ad4a4",
        "keyword": "#c6a4f0",
        "function": "#f0b062",
        "className": "#f2d084",
        "regex": "#e68ea8",
    },
    "wallpapers": {
        "home": {
            "src": "assets/edoras-dark-home.svg",
            "rendering": "auto",
            "opacity": 0.92,
        },
        "chat": {
            "src": "assets/edoras-dark-chat.svg",
            "rendering": "auto",
            "opacity": 0.58,
        },
    },
}


def rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = rel_luminance(fg), rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def check_wcag(theme: dict) -> bool:
    seeds = theme["seeds"]
    syntax = theme["syntax"]
    checks = [
        ("foreground / background", seeds["foreground"], seeds["background"], 4.5),
        ("foreground / card", seeds["foreground"], seeds["card"], 4.5),
        ("foreground / cardStrong", seeds["foreground"], seeds["cardStrong"], 4.5),
        ("primaryForeground / primary", seeds["primaryForeground"], seeds["primary"], 4.5),
        ("codeForeground / background", seeds["codeForeground"], seeds["background"], 4.5),
        ("codeForeground / card", seeds["codeForeground"], seeds["card"], 4.5),
        ("codeForeground / cardStrong", seeds["codeForeground"], seeds["cardStrong"], 4.5),
        ("link / background", seeds["link"], seeds["background"], 4.5),
        ("link / card", seeds["link"], seeds["card"], 4.5),
        ("link / cardStrong", seeds["link"], seeds["cardStrong"], 4.5),
        ("success / background", seeds["success"], seeds["background"], 4.5),
        ("success / card", seeds["success"], seeds["card"], 4.5),
        ("success / cardStrong", seeds["success"], seeds["cardStrong"], 4.5),
        ("warning / background", seeds["warning"], seeds["background"], 4.5),
        ("warning / card", seeds["warning"], seeds["card"], 4.5),
        ("warning / cardStrong", seeds["warning"], seeds["cardStrong"], 4.5),
        ("error / background", seeds["error"], seeds["background"], 4.5),
        ("error / card", seeds["error"], seeds["card"], 4.5),
        ("error / cardStrong", seeds["error"], seeds["cardStrong"], 4.5),
    ]
    for tok, color in syntax.items():
        for surface_key in ("background", "card", "cardStrong"):
            checks.append((f"syntax.{tok} / {surface_key}", color, seeds[surface_key], 4.5))

    print(f"WCAG 2.1 Contrast Check ({theme['id']}):")
    ok = True
    min_ratio = 99.0
    min_pair = ""
    for name, fg, bg, req in checks:
        ratio = contrast_ratio(fg, bg)
        if ratio < min_ratio:
            min_ratio = ratio
            min_pair = f"{name} ({fg} on {bg})"
        if ratio < req:
            ok = False
            print(f"  LOW   {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
    if ok:
        print(f"  PASS  All {len(checks)} pairs >= 4.5:1 (min {min_ratio:.2f}:1 on {min_pair})")
    return ok


# ---------------------------------------------------------------------------
# DARK MODE ELEMENT BUILDERS (edoras-night-base.jpg, 1344x756)
# ---------------------------------------------------------------------------


def build_meduseld_firelight() -> str:
    """Warm golden firelight breathing from Meduseld's arched timber doors, eaves, and village cottages."""
    # (cx, cy, rx, ry, dur, delay, cls)
    windows = [
        # Meduseld front triple arched doors & porch
        (848, 294, 28, 30, 5.7, -0.8, "hearth-a"),
        (816, 298, 20, 24, 6.9, -2.6, "hearth-b"),
        (878, 296, 20, 24, 6.1, -4.1, "hearth-c"),
        (792, 304, 16, 18, 7.3, -1.7, "hearth-a"),
        # Upper front gable eaves & stairs warm spill
        (848, 258, 32, 16, 8.3, -3.4, "hearth-b"),
        (810, 336, 22, 14, 6.7, -5.2, "hearth-c"),
        # Right flank timber windows & side arched doorway
        (924, 294, 14, 16, 5.3, -1.1, "hearth-b"),
        (948, 294, 14, 16, 7.1, -3.9, "hearth-c"),
        (972, 296, 14, 16, 6.3, -0.5, "hearth-a"),
        (994, 298, 14, 16, 5.9, -2.3, "hearth-b"),
        (1016, 302, 22, 24, 6.5, -4.7, "hearth-a"),
        # Roof dormers
        (964, 232, 13, 11, 7.9, -2.8, "hearth-c"),
        (988, 238, 12, 10, 6.1, -1.4, "hearth-b"),
        # Village cottage windows below Meduseld
        (714, 354, 15, 13, 7.7, -3.1, "hearth-a"),
        (916, 386, 15, 13, 5.5, -0.9, "hearth-b"),
        (954, 390, 14, 12, 8.1, -4.5, "hearth-c"),
        (1162, 456, 22, 16, 6.9, -2.1, "hearth-a"),
    ]
    return "\n        ".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#hearthHalo)" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for cx, cy, rx, ry, dur, delay, cls in windows
    )


def build_gate_braziers() -> str:
    """Flickering fire braziers flanking the palisade gates and Meduseld porch with soft radial halos."""
    # (cx, cy, r_halo, rx_core, ry_core, h_dur, h_del, c_dur, c_del)
    braziers = [
        (624, 474, 30, 4.4, 6.0, 1.93, -0.41, 1.57, -0.83),   # Left gate - left brazier
        (688, 482, 28, 4.2, 5.6, 2.27, -1.19, 1.79, -0.37),   # Left gate - right brazier
        (1020, 512, 30, 4.4, 6.0, 2.11, -0.73, 1.63, -1.11),  # Main gate - left brazier
        (1090, 508, 28, 4.2, 5.6, 2.41, -1.53, 1.87, -0.61),  # Main gate - right brazier
        (826, 298, 18, 2.8, 3.8, 1.73, -0.29, 1.49, -0.97),   # Meduseld porch left torch
        (866, 298, 18, 2.8, 3.8, 2.33, -1.07, 1.97, -0.53),   # Meduseld porch right torch
    ]
    halos = []
    cores = []
    for cx, cy, rh, rxc, ryc, h_dur, h_del, c_dur, c_del in braziers:
        halos.append(
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#brazierHalo)" class="brazier-halo-flicker" '
            f'style="animation-duration:{h_dur:.2f}s;animation-delay:{h_del:.2f}s"/>'
        )
        cores.append(
            f'<ellipse cx="{cx}" cy="{cy - 1}" rx="{rxc:.1f}" ry="{ryc:.1f}" fill="url(#brazierCore)" '
            f'class="brazier-core-flicker" style="animation-duration:{c_dur:.2f}s;animation-delay:{c_del:.2f}s"/>'
        )
    return (
        f'<g id="brazier-halos">\n        ' + "\n        ".join(halos) + "\n      </g>\n"
        f'      <g id="brazier-cores" filter="url(#blurTight)">\n        ' + "\n        ".join(cores) + "\n      </g>"
    )


def build_alpine_stars() -> str:
    """19 crisp twinkling alpine stars in the open dark sky above Edoras and the White Mountains."""
    # (x, y, r, dur, delay, cls)
    stars = [
        (68, 46, 1.2, 4.7, -0.6, "star-twinkle-a"),
        (142, 92, 1.0, 6.1, -2.9, "star-twinkle-b"),
        (215, 38, 1.3, 5.3, -1.4, "star-twinkle-a"),
        (286, 114, 1.0, 7.1, -4.2, "star-twinkle-b"),
        (358, 54, 1.2, 4.3, -3.1, "star-twinkle-a"),
        (445, 32, 1.1, 5.9, -0.9, "star-twinkle-b"),
        (524, 96, 1.0, 6.7, -2.3, "star-twinkle-a"),
        (602, 48, 1.3, 5.1, -3.8, "star-twinkle-b"),
        (684, 78, 1.0, 7.3, -1.7, "star-twinkle-a"),
        (748, 36, 1.2, 4.9, -4.5, "star-twinkle-b"),
        (108, 152, 0.9, 6.3, -2.1, "star-twinkle-a"),
        (246, 146, 1.0, 5.5, -0.4, "star-twinkle-b"),
        (492, 148, 0.9, 6.9, -3.6, "star-twinkle-a"),
        (645, 138, 0.9, 4.6, -1.9, "star-twinkle-b"),
        (940, 44, 1.1, 5.7, -2.8, "star-twinkle-a"),
        (1035, 76, 1.0, 6.5, -1.2, "star-twinkle-b"),
        (1128, 42, 1.2, 5.1, -3.5, "star-twinkle-a"),
        (1212, 94, 1.0, 7.3, -2.4, "star-twinkle-b"),
        (1288, 52, 1.1, 4.9, -0.8, "star-twinkle-a"),
    ]
    return "\n      ".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="#eef5ff" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for x, y, r, dur, delay, cls in stars
    )


def build_alpine_mist(is_home: bool) -> str:
    """Faint moonlit mist ribbon drifting across the alpine snow peaks and valley floor."""
    op = "0.84" if is_home else "0.48"
    wisps = [
        (260, 268, 185, 24, 53.3, -12.4),  # Left alpine peak moonlit mist ribbon
        (455, 298, 165, 22, 67.1, -31.8),  # Mid-left snow ridge mist ribbon
        (295, 412, 235, 34, 79.3, -44.6),  # Valley floor mist pool
        (1230, 398, 155, 26, 61.7, -19.2), # Far-right alpine valley mist
    ]
    inner = "\n        ".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#alpineMistGrad)" '
        f'class="mist-drift" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for cx, cy, rx, ry, dur, delay in wisps
    )
    return f'<g id="alpine-mist" opacity="{op}" style="mix-blend-mode:screen">\n        {inner}\n      </g>'


# ---------------------------------------------------------------------------
# LIGHT MODE ELEMENT BUILDERS (edoras-day-base.jpg, 1344x756)
# ---------------------------------------------------------------------------


def build_chimney_smoke(is_home: bool) -> str:
    """Soft S-curve hearth smoke rising from Meduseld's main roof vent (and a faint village chimney)."""
    op = "0.78" if is_home else "0.42"
    # Puffs rising from Meduseld's central roof vent (942, 236) + village cottage chimney (1116, 472)
    meduseld_puffs = [
        (942, 236, 9, 6, 13.7, -1.2, "smoke-rise-a"),
        (944, 235, 11, 7, 13.7, -5.8, "smoke-rise-b"),
        (941, 237, 10, 6.5, 13.7, -10.3, "smoke-rise-a"),
    ]
    cottage_puffs = [
        (1116, 472, 7, 5, 11.3, -2.4, "smoke-rise-b"),
        (1117, 471, 8, 5.5, 11.3, -7.9, "smoke-rise-a"),
    ]
    puffs = meduseld_puffs + (cottage_puffs if is_home else [])
    inner = "\n        ".join(
        f'<g transform="translate({x},{y})">'
        f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="url(#chimneySmokeGrad)" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for x, y, rx, ry, dur, delay, cls in puffs
    )
    return f'<g id="chimney-smoke" opacity="{op}">\n        {inner}\n      </g>'


def build_grass_wind_waves(is_home: bool) -> str:
    """Rippling golden grass wind-waves sweeping gently across the sunlit Rohan hills."""
    op = "0.86" if is_home else "0.48"
    # (cx, cy, rx, ry, rot_deg, dur, delay, cls)
    waves = [
        (220, 625, 175, 22, -6, 19.3, -3.4, "grass-wave-a"),
        (480, 668, 210, 26, -4, 23.7, -11.2, "grass-wave-b"),
        (720, 695, 185, 22, -2, 29.1, -17.8, "grass-wave-a"),
        (1060, 672, 165, 20, 3, 21.9, -7.6, "grass-wave-b"),
        (360, 565, 145, 16, -8, 25.3, -14.5, "grass-wave-a"),
    ]
    inner = "\n        ".join(
        f'<g transform="translate({cx},{cy}) rotate({rot})">'
        f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="url(#grassWaveGrad)" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for cx, cy, rx, ry, rot, dur, delay, cls in waves
    )
    return f'<g id="grass-wind-waves" opacity="{op}" style="mix-blend-mode:soft-light">\n        {inner}\n      </g>'


def build_rohan_banners() -> str:
    """Fluttering green-and-gold Rohan banners near Meduseld and the palisade gates (Home-only)."""
    # Each banner has a green cloth body and gold trim stripe, anchored at left center.
    # (x, y, scale, dur, delay)
    banners = [
        (1008, 214, 1.35, 2.17, -0.31),  # Main Rohan standard above Meduseld
        (775, 315, 0.85, 2.53, -1.14),   # Left terrace banner
        (1033, 397, 0.62, 2.89, -1.87),  # Main palisade gate - left pennant
        (1071, 397, 0.62, 3.19, -0.73),  # Main palisade gate - right pennant
        (676, 349, 0.56, 2.71, -1.42),   # Left watchtower pennant
    ]
    out = []
    for x, y, sc, dur, delay in banners:
        out.append(
            f'<g transform="translate({x},{y}) scale({sc:.2f})">'
            f'<g class="banner-wave" style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s">'
            f'<path d="M 0 0 L 22 4 L 18 9 L 23 13 L 0 11 Z" fill="#2c5c34"/>'
            f'<path d="M 1 4.5 L 18 7.5 L 17 9.2 L 1 6.8 Z" fill="#d9b24c"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


def build_road_riders() -> str:
    """Distant tiny horse-rider silhouettes trotting along Edoras's winding dirt road (Home-only)."""
    # Simple distant silhouette of a horse & rider (~10x8 px at scale 1.0)
    rider_shape = (
        '<path d="M -5 2 L -3 -1 L 1 -1.5 L 3.5 -3 L 5 -2.5 L 4 -1 L 2.5 0.5 L 3.5 3.5 '
        'L 2.2 3.5 L 1.2 1 L -1.8 1 L -2.8 3.5 L -4 3.5 L -3.2 0.8 Z" fill="#3a2f24"/>'
        '<path d="M -1 -1.2 L 0.2 -4.8 L 1.5 -4.6 L 1.0 -1.2 Z" fill="#2e241b"/>'
    )
    # Two riders on coprime prime cycles (67s and 83s) following the lower-right winding road toward the gate
    return (
        f'<g class="rider-path-a" style="animation-duration:67s;animation-delay:-19s">'
        f'<g class="rider-trot" style="animation-duration:0.89s">{rider_shape}</g>'
        f"</g>\n      "
        f'<g class="rider-path-b" style="animation-duration:83s;animation-delay:-53s">'
        f'<g class="rider-trot" style="animation-duration:0.97s">{rider_shape}</g>'
        f"</g>"
    )


def build_mountain_hawks() -> str:
    """High gliding mountain hawks soaring across the open alpine sky (Home-only)."""
    # (x, y, scale, glide_dur, glide_delay, cls, flap_dur, flap_delay)
    hawks = [
        (210, 108, 0.95, 41.3, -6.4, "hawk-a", 1.37, -0.23),
        (258, 126, 0.78, 47.9, -19.2, "hawk-b", 1.59, -0.71),
        (515, 86, 0.72, 53.7, -31.8, "hawk-a", 1.73, -1.04),
        (1110, 92, 0.76, 59.3, -14.7, "hawk-b", 1.49, -0.48),
    ]
    out = []
    for x, y, sc, g_dur, g_del, cls, f_dur, f_del in hawks:
        out.append(
            f'<g transform="translate({x},{y}) scale({sc:.2f})">'
            f'<g class="{cls}" style="animation-duration:{g_dur:.1f}s;animation-delay:{g_del:.1f}s">'
            f'<path d="M -7 1.2 Q -3.5 -2.6 0 0 Q 3.5 -2.6 7 1.2" fill="none" stroke="#3c3329" '
            f'stroke-width="1.35" stroke-linecap="round" class="hawk-flap" '
            f'style="animation-duration:{f_dur:.2f}s;animation-delay:{f_del:.2f}s"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


# ---------------------------------------------------------------------------
# SVG RENDERER
# ---------------------------------------------------------------------------


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    is_home = surface == "home"
    y_shift = -36 if is_home else 0

    base_bg = "#0d121b" if is_dark else "#f3ede0"
    img_filter = "" if is_dark else ' filter="url(#dayWarmth)"'

    if is_home:
        extra_fade = '<rect x="0" y="555" width="1344" height="201" fill="url(#homeBottomFade)"/>'
        surface_grad = f"""    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{base_bg}" stop-opacity="0.72"/>
      <stop offset="85%" stop-color="{base_bg}" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>"""
    else:
        extra_fade = '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'
        surface_grad = f"""    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.20 if is_dark else 0.05}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.34 if is_dark else 0.14}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.58 if is_dark else 0.26}"/>
    </radialGradient>"""

    if is_dark:
        firelight_xml = build_meduseld_firelight()
        braziers_xml = build_gate_braziers()
        stars_xml = build_alpine_stars()
        mist_xml = build_alpine_mist(is_home)

        hearth_op = "0.94" if is_home else "0.56"
        brazier_op = "1" if is_home else "0.66"
        stars_op = "0.94" if is_home else "0.58"

        defs_mode = """    <filter id="blurTight" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.5"/>
    </filter>

    <!-- Night Alpine Mist, Hearth Firelight & Brazier Gradients -->
    <radialGradient id="alpineMistGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#b4c9e6" stop-opacity="0.16"/>
      <stop offset="58%" stop-color="#7691b8" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#334866" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hearthHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffcf75" stop-opacity="0.54"/>
      <stop offset="48%" stop-color="#e88a28" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#8c3208" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="brazierHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffd26e" stop-opacity="0.88"/>
      <stop offset="34%" stop-color="#f0721c" stop-opacity="0.46"/>
      <stop offset="70%" stop-color="#a82806" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#5e0e02" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="brazierCore" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff7d4" stop-opacity="1"/>
      <stop offset="50%" stop-color="#ffb43b" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="#e34d0e" stop-opacity="0.28"/>
    </radialGradient>"""
        if is_home:
            defs_mode += """
    <linearGradient id="shootingStarTail" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#f4f9ff" stop-opacity="0.90"/>
      <stop offset="32%" stop-color="#c8e2ff" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#8eb8eb" stop-opacity="0"/>
    </linearGradient>"""

        home_night_css = (
            """    /* Rare Faint Shooting Star Above the White Mountains (Dark Home-only, 113s cycle) */
    @keyframes shootingStar {
      0%, 52.0% { transform: translate(0px, 0px); opacity: 0; }
      52.22% { transform: translate(-36px, 13px); opacity: 0.72; }
      52.75% { transform: translate(-126px, 46px); opacity: 0.54; }
      53.10%, 100% { transform: translate(-182px, 66px); opacity: 0; }
    }
    .shooting-star-streak { animation: shootingStar 113s linear infinite -43s; }"""
            if is_home
            else ""
        )

        reduced_home_night = (
            "\n      .shooting-star-streak { opacity: 0; display: none; }" if is_home else ""
        )

        style_mode = f"""    /* Alpine Stars, Moonlit Mist, Breathing Meduseld Firelight and Flickering Gate Braziers */
    @keyframes starTwinkleA {{
      0%, 100% {{ opacity: 0.24; transform: scale(0.80); }}
      36% {{ opacity: 1; transform: scale(1.20); }}
      68% {{ opacity: 0.42; transform: scale(0.92); }}
    }}
    @keyframes starTwinkleB {{
      0%, 100% {{ opacity: 0.34; transform: scale(0.86); }}
      24% {{ opacity: 0.96; transform: scale(1.16); }}
      58% {{ opacity: 0.26; transform: scale(0.82); }}
      82% {{ opacity: 0.78; transform: scale(1.06); }}
    }}
    @keyframes mistDrift {{
      0%, 100% {{ transform: translate(-28px, 2px); opacity: 0.42; }}
      50% {{ transform: translate(34px, -4px); opacity: 0.84; }}
    }}
    @keyframes hearthA {{
      0%, 100% {{ opacity: 0.62; }}
      28% {{ opacity: 0.98; }}
      56% {{ opacity: 0.72; }}
      82% {{ opacity: 0.92; }}
    }}
    @keyframes hearthB {{
      0%, 100% {{ opacity: 0.86; }}
      22% {{ opacity: 0.58; }}
      52% {{ opacity: 1.00; }}
      78% {{ opacity: 0.74; }}
    }}
    @keyframes hearthC {{
      0%, 100% {{ opacity: 0.70; }}
      34% {{ opacity: 0.56; }}
      64% {{ opacity: 0.96; }}
      88% {{ opacity: 0.68; }}
    }}
    @keyframes brazierHaloFlicker {{
      0%, 100% {{ transform: scale(0.92); opacity: 0.82; }}
      36% {{ transform: scale(1.10); opacity: 1.0; }}
      70% {{ transform: scale(0.96); opacity: 0.88; }}
    }}
    @keyframes brazierCoreFlicker {{
      0%, 100% {{ transform: scale(0.94); opacity: 0.88; }}
      30% {{ transform: scale(1.07); opacity: 1.0; }}
      62% {{ transform: scale(0.91); opacity: 0.84; }}
      84% {{ transform: scale(1.04); opacity: 0.96; }}
    }}
    .star-twinkle-a {{ transform-box: fill-box; transform-origin: center; animation: starTwinkleA 5.4s ease-in-out infinite; }}
    .star-twinkle-b {{ transform-box: fill-box; transform-origin: center; animation: starTwinkleB 6.2s ease-in-out infinite; }}
    .mist-drift {{ animation: mistDrift 59s ease-in-out infinite; }}
    .hearth-a {{ animation: hearthA 6.3s ease-in-out infinite; }}
    .hearth-b {{ animation: hearthB 7.1s ease-in-out infinite; }}
    .hearth-c {{ animation: hearthC 5.9s ease-in-out infinite; }}
    .brazier-halo-flicker {{ transform-box: fill-box; transform-origin: center; animation: brazierHaloFlicker 2.1s ease-in-out infinite; }}
    .brazier-core-flicker {{ transform-box: fill-box; transform-origin: center; animation: brazierCoreFlicker 1.7s ease-in-out infinite; }}
{home_night_css}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .hearth-a, .hearth-b, .hearth-c {{ opacity: 0.82; }}
      .brazier-halo-flicker, .brazier-core-flicker {{ opacity: 0.90; transform: none; }}
      .star-twinkle-a, .star-twinkle-b {{ opacity: 0.78; transform: none; }}
      .mist-drift {{ opacity: 0.56; }}{reduced_home_night}
    }}"""

        shooting_star_xml = (
            """
      <!-- Rare faint shooting star above the White Mountains (Dark Home-only) -->
      <g id="shooting-star" opacity="0.62">
        <g transform="translate(540,62)">
          <g class="shooting-star-streak">
            <line x1="0" y1="0" x2="60" y2="-22" stroke="url(#shootingStarTail)" stroke-width="1.3" stroke-linecap="round"/>
            <circle cx="0" cy="0" r="1.4" fill="#f7fbff"/>
          </g>
        </g>
      </g>"""
            if is_home
            else ""
        )

        mode_fx = f"""
    <!-- 2. Crisp Twinkling Alpine Stars & Rare Shooting Star -->
    <g id="night-sky-fx" opacity="{stars_op}" style="mix-blend-mode:screen">
      {stars_xml}{shooting_star_xml}
    </g>

    <!-- 3. Faint Alpine Snow-Peak & Valley Moonlit Mist Ribbon -->
    {mist_xml}

    <!-- 4. Warm Golden Firelight Breathing from Meduseld & Village Cottages -->
    <g id="meduseld-firelight" opacity="{hearth_op}" style="mix-blend-mode:screen">
      {firelight_xml}
    </g>

    <!-- 5. Flickering Palisade Gate Braziers & Porch Torches -->
    <g id="gate-braziers" opacity="{brazier_op}" style="mix-blend-mode:screen">
      {braziers_xml}
    </g>"""
    else:
        smoke_xml = build_chimney_smoke(is_home)
        grass_xml = build_grass_wind_waves(is_home)

        defs_mode = """    <filter id="alpineCloud" x="-25%" y="-35%" width="150%" height="170%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.011 0.022" numOctaves="3" seed="24" result="rawNoise"/>
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                3.0 0 0 0 -0.84" result="cloudAlpha"/>
      <feComposite in="SourceGraphic" in2="cloudAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="1.6"/>
    </filter>
    <filter id="dayWarmth" color-interpolation-filters="sRGB">
      <feColorMatrix type="saturate" values="1.06" result="sat"/>
      <feComponentTransfer in="sat">
        <feFuncR type="linear" slope="0.96" intercept="0.0"/>
        <feFuncG type="linear" slope="0.95" intercept="0.0"/>
        <feFuncB type="linear" slope="0.93" intercept="0.0"/>
      </feComponentTransfer>
    </filter>

    <!-- White Mountains Skyline Mask (clouds pass cleanly behind the snow-dusted peaks & Meduseld) -->
    <mask id="mountainSkyMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="756">
      <rect x="0" y="0" width="1344" height="756" fill="#000000"/>
      <path d="M 0 0 L 1344 0 L 1344 185 L 1305 182 L 1225 152 L 1140 185 L 1040 200 L 965 145 L 855 88 L 735 152 L 695 195 L 610 175 L 470 238 L 395 300 L 290 215 L 175 260 L 75 265 L 0 285 Z"
            fill="#ffffff"/>
    </mask>

    <!-- Day Alpine Cloud Gradient -->
    <radialGradient id="dayCloudGrad" cx="50%" cy="44%" r="50%">
      <stop offset="0%" stop-color="#fffdf8" stop-opacity="0.92"/>
      <stop offset="52%" stop-color="#f4f7fb" stop-opacity="0.74"/>
      <stop offset="82%" stop-color="#dce8f4" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#cedff0" stop-opacity="0"/>
    </radialGradient>
    <!-- Subtle Plains Cloud Shadow Gradient -->
    <radialGradient id="plainsShadowGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#383020" stop-opacity="0.11"/>
      <stop offset="58%" stop-color="#3c3424" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#3c3424" stop-opacity="0"/>
    </radialGradient>
    <!-- Golden Grass Wind-Wave Highlight -->
    <radialGradient id="grassWaveGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffe79e" stop-opacity="0.28"/>
      <stop offset="55%" stop-color="#ebd078" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#d4b458" stop-opacity="0"/>
    </radialGradient>
    <!-- Meduseld Chimney Smoke Gradient -->
    <radialGradient id="chimneySmokeGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f5f2ea" stop-opacity="0.56"/>
      <stop offset="55%" stop-color="#e6e1d5" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#d6d0c4" stop-opacity="0"/>
    </radialGradient>"""

        if is_home:
            banners_xml = build_rohan_banners()
            riders_xml = build_road_riders()
            hawks_xml = build_mountain_hawks()
            home_day_css = """    @keyframes bannerWave {
      0%, 100% { transform: skewY(0deg) scaleX(1); }
      38% { transform: skewY(6deg) scaleX(0.86); }
      72% { transform: skewY(2deg) scaleX(0.95); }
    }
    @keyframes riderPathA {
      0% { transform: translate(925px, 616px) scale(0.92); opacity: 0; }
      8% { opacity: 0.82; }
      34% { transform: translate(1058px, 566px) scale(0.84); opacity: 0.85; }
      58% { transform: translate(1072px, 538px) scale(0.76); opacity: 0.82; }
      80% { transform: translate(998px, 502px) scale(0.68); opacity: 0.78; }
      94% { opacity: 0.65; }
      100% { transform: translate(1044px, 464px) scale(0.60); opacity: 0; }
    }
    @keyframes riderPathB {
      0% { transform: translate(1042px, 466px) scale(0.60); opacity: 0; }
      10% { opacity: 0.76; }
      32% { transform: translate(996px, 504px) scale(0.68); opacity: 0.80; }
      60% { transform: translate(1070px, 540px) scale(0.78); opacity: 0.84; }
      88% { opacity: 0.78; }
      100% { transform: translate(932px, 614px) scale(0.90); opacity: 0; }
    }
    @keyframes riderTrot {
      0%, 100% { transform: translateY(0px); }
      50% { transform: translateY(-1.2px); }
    }
    @keyframes hawkGlideA {
      0% { transform: translate(-80px, 12px); opacity: 0; }
      14% { opacity: 0.88; }
      52% { transform: translate(115px, -16px); opacity: 0.88; }
      86% { opacity: 0.82; }
      100% { transform: translate(295px, 6px); opacity: 0; }
    }
    @keyframes hawkGlideB {
      0% { transform: translate(240px, -8px); opacity: 0; }
      15% { opacity: 0.84; }
      55% { transform: translate(65px, 14px); opacity: 0.84; }
      85% { opacity: 0.78; }
      100% { transform: translate(-95px, -6px); opacity: 0; }
    }
    @keyframes hawkFlap {
      0%, 100% { transform: scaleY(1); }
      22% { transform: scaleY(0.34); }
      44% { transform: scaleY(0.96); }
      66%, 88% { transform: scaleY(0.84); }
    }
    .banner-wave { transform-box: fill-box; transform-origin: left center; animation: bannerWave 2.53s ease-in-out infinite; }
    .rider-path-a { animation: riderPathA 67s linear infinite; }
    .rider-path-b { animation: riderPathB 83s linear infinite; }
    .rider-trot { animation: riderTrot 0.89s ease-in-out infinite; }
    .hawk-a { animation: hawkGlideA 41.3s ease-in-out infinite; }
    .hawk-b { animation: hawkGlideB 47.9s ease-in-out infinite; }
    .hawk-flap { transform-box: fill-box; transform-origin: center; animation: hawkFlap 1.37s ease-in-out infinite; }"""
            reduced_home_day = (
                "\n      .rider-path-a, .rider-path-b { opacity: 0; display: none; }"
                "\n      .hawk-a, .hawk-b { opacity: 0; display: none; }"
            )
            home_day_fx = f"""
    <!-- 5. Fluttering Green-and-Gold Rohan Banners (Home only) -->
    <g id="rohan-banners" opacity="0.92">
      {banners_xml}
    </g>

    <!-- 6. Distant Horse-Rider Silhouettes on the Winding Road (Home only) -->
    <g id="road-riders">
      {riders_xml}
    </g>

    <!-- 7. High Gliding Mountain Hawks (Home only) -->
    <g id="mountain-hawks" opacity="0.78">
      {hawks_xml}
    </g>"""
        else:
            home_day_css = ""
            reduced_home_day = ""
            home_day_fx = ""

        style_mode = f"""    /* Day Alpine Clouds, Plains Cloud Shadows, Golden Grass Waves, and Chimney Smoke{", Banners, Riders and Hawks" if is_home else ""} */
    @keyframes cloudFloat {{
      0% {{ transform: translateX(-320px); opacity: 0; }}
      10% {{ opacity: 0.90; }}
      88% {{ opacity: 0.90; }}
      100% {{ transform: translateX(1260px); opacity: 0; }}
    }}
    @keyframes plainsShadowDrift {{
      0% {{ transform: translateX(-280px); opacity: 0; }}
      12% {{ opacity: 1; }}
      86% {{ opacity: 1; }}
      100% {{ transform: translateX(1260px); opacity: 0; }}
    }}
    @keyframes grassWaveA {{
      0% {{ transform: translateX(-110px) scaleX(0.92); opacity: 0; }}
      22% {{ opacity: 0.85; }}
      76% {{ opacity: 0.72; }}
      100% {{ transform: translateX(145px) scaleX(1.08); opacity: 0; }}
    }}
    @keyframes grassWaveB {{
      0% {{ transform: translateX(-95px) scaleX(0.94); opacity: 0; }}
      26% {{ opacity: 0.78; }}
      72% {{ opacity: 0.68; }}
      100% {{ transform: translateX(135px) scaleX(1.06); opacity: 0; }}
    }}
    @keyframes smokeRiseA {{
      0% {{ transform: translate(0px, 0px) scale(0.55); opacity: 0; }}
      16% {{ transform: translate(6px, -10px) scale(0.85); opacity: 0.68; }}
      48% {{ transform: translate(-4px, -26px) scale(1.25); opacity: 0.46; }}
      78% {{ transform: translate(12px, -44px) scale(1.70); opacity: 0.20; }}
      100% {{ transform: translate(22px, -60px) scale(2.05); opacity: 0; }}
    }}
    @keyframes smokeRiseB {{
      0% {{ transform: translate(0px, 0px) scale(0.50); opacity: 0; }}
      18% {{ transform: translate(-5px, -11px) scale(0.88); opacity: 0.64; }}
      52% {{ transform: translate(9px, -28px) scale(1.30); opacity: 0.42; }}
      80% {{ transform: translate(2px, -46px) scale(1.75); opacity: 0.18; }}
      100% {{ transform: translate(18px, -62px) scale(2.10); opacity: 0; }}
    }}
    .cloud-1 {{ animation: cloudFloat 149s linear infinite -37s; }}
    .cloud-2 {{ animation: cloudFloat 181s linear infinite -109s; }}
    .cloud-shadow-1 {{ animation: plainsShadowDrift 79s linear infinite -23s; }}
    .cloud-shadow-2 {{ animation: plainsShadowDrift 113s linear infinite -67s; }}
    .grass-wave-a {{ transform-box: fill-box; transform-origin: center; animation: grassWaveA 19.3s ease-in-out infinite; }}
    .grass-wave-b {{ transform-box: fill-box; transform-origin: center; animation: grassWaveB 23.7s ease-in-out infinite; }}
    .smoke-rise-a {{ transform-box: fill-box; transform-origin: center; animation: smokeRiseA 13.7s ease-out infinite; }}
    .smoke-rise-b {{ transform-box: fill-box; transform-origin: center; animation: smokeRiseB 13.7s ease-out infinite; }}
{home_day_css}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .cloud-1 {{ transform: translateX(150px); opacity: 0.80; }}
      .cloud-2 {{ transform: translateX(520px); opacity: 0.72; }}
      .cloud-shadow-1 {{ transform: translateX(180px); opacity: 0.70; }}
      .cloud-shadow-2 {{ transform: translateX(620px); opacity: 0.62; }}
      .grass-wave-a, .grass-wave-b {{ opacity: 0; }}
      .smoke-rise-a, .smoke-rise-b {{ opacity: 0.24; transform: translate(8px, -18px) scale(1.1); }}{reduced_home_day}
    }}"""

        shadow_op = "0.92" if is_home else "0.62"
        mode_fx = f"""
    <!-- 2. Soft Drifting Alpine Clouds behind the White Mountains (static inner filter for GPU cache) -->
    <g id="day-clouds" mask="url(#mountainSkyMask)">
      <g class="cloud-1">
        <g filter="url(#alpineCloud)">
          <ellipse cx="170" cy="88" rx="165" ry="36" fill="url(#dayCloudGrad)"/>
          <ellipse cx="245" cy="72" rx="115" ry="40" fill="url(#dayCloudGrad)"/>
        </g>
      </g>
      <g class="cloud-2">
        <g filter="url(#alpineCloud)">
          <ellipse cx="150" cy="148" rx="145" ry="28" fill="url(#dayCloudGrad)" opacity="0.88"/>
          <ellipse cx="215" cy="134" rx="95" ry="30" fill="url(#dayCloudGrad)" opacity="0.92"/>
        </g>
      </g>
    </g>

    <!-- 2b. Subtle Drifting Cloud Shadows across the Golden Plains -->
    <g id="plains-cloud-shadows" opacity="{shadow_op}" style="mix-blend-mode:multiply">
      <ellipse cx="160" cy="618" rx="235" ry="42" fill="url(#plainsShadowGrad)" class="cloud-shadow-1"/>
      <ellipse cx="200" cy="686" rx="285" ry="48" fill="url(#plainsShadowGrad)" class="cloud-shadow-2"/>
    </g>

    <!-- 3. Rippling Golden Grass Wind-Waves across the Hillside -->
    {grass_xml}

    <!-- 4. Soft S-Curve Chimney Smoke Rising from Meduseld -->
    {smoke_xml}{home_day_fx}"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
{defs_mode}

    <!-- Surface Fade -->
{surface_grad}
  </defs>

  <style>
{style_mode}
  </style>

  <!-- Base theme fill -->
  <rect width="1344" height="756" fill="{base_bg}"/>

  <g transform="translate(0, {y_shift})">
    <!-- 1. Photorealistic Edoras — Meduseld Matte Painting Base -->
    <image href="data:image/jpeg;base64,{b64_img}" x="0" y="0" width="1344" height="756" preserveAspectRatio="none"{img_filter}/>
    {mode_fx}
  </g>

  <!-- Surface-specific edge glaze / Home bottom fade -->
  {extra_fade}
</svg>
"""


def main() -> int:
    for src in (SRC_DAY, SRC_NIGHT):
        if not src.is_file():
            print(f"ERROR: Missing source matte painting: {src}", file=sys.stderr)
            return 1

    for theme in (THEME_LIGHT, THEME_DARK):
        if not check_wcag(theme):
            print(f"ERROR: WCAG contrast check failed for {theme['id']}!", file=sys.stderr)
            return 1

    THEMES_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for theme in (THEME_LIGHT, THEME_DARK):
        theme_path = THEMES_DIR / f"{theme['id']}.json"
        theme_json = json.dumps(theme, indent=2) + "\n"
        theme_path.write_text(theme_json, encoding="utf-8")
        assert len(theme_json.encode("utf-8")) <= 64 * 1024
        print(f"Wrote {theme_path.relative_to(ROOT)} ({len(theme_json.encode('utf-8')):,} bytes)")

    b64_day = base64.b64encode(SRC_DAY.read_bytes()).decode("ascii")
    b64_night = base64.b64encode(SRC_NIGHT.read_bytes()).decode("ascii")

    jobs = [
        (b64_day, "light", "home", "edoras-light-home.svg"),
        (b64_day, "light", "chat", "edoras-light-chat.svg"),
        (b64_night, "dark", "home", "edoras-dark-home.svg"),
        (b64_night, "dark", "chat", "edoras-dark-chat.svg"),
    ]
    for b64_img, variant, surface, fname in jobs:
        svg = render_svg(b64_img, variant, surface)
        out_path = ASSETS_DIR / fname
        out_path.write_text(svg, encoding="utf-8")
        sz = out_path.stat().st_size
        assert sz <= SVG_BUDGET_BYTES, f"{fname} exceeds {SVG_BUDGET_BYTES} bytes: {sz}"
        assert "<!DOCTYPE" not in svg and "<script" not in svg.lower()
        assert "{{" not in svg and "}}" not in svg, f"Found unescaped braces in {fname}"
        assert "prefers-reduced-motion" in svg
        root = ET.fromstring(svg)
        assert root.tag == "{http://www.w3.org/2000/svg}svg"
        print(f"Wrote {out_path.relative_to(ROOT)} ({sz:,} bytes / {sz / 1024:.1f} KiB) - XML OK")

    print("All checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
