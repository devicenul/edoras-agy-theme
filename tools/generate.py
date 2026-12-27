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
        "sidebar": "#ded2bc",
        "card": "#faf7f0",
        "homeGlow": "#c4923426",
        "border": "#382b183d",
        "cardBorder": "#382b184d",
        "link": "#1f573d",
        "success": "#1d5c37",
        "warning": "#7a4906",
        "error": "#9c2a22",
        "sidebarStrong": "#d2c4a9",
        "cardStrong": "#f2ecdf",
        "borderStrong": "#2e221261",
        "cardBorderStrong": "#2e221273",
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
            "opacity": 0.72,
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
    """Warm golden firelight breathing from Meduseld's arched timber doors, upper clerestory, flank windows, and lit village cottages."""
    # (cx, cy, rx, ry, dur, delay, cls)
    windows = [
        # Meduseld front triple arched doors & upper front gable window strip
        (851, 329, 13, 18, 5.7, -0.8, "hearth-a"),
        (867, 329, 15, 19, 6.9, -2.6, "hearth-b"),
        (882, 329, 14, 18, 6.1, -4.1, "hearth-c"),
        (869, 299, 27, 9, 7.3, -1.7, "hearth-a"),
        (866, 275, 16, 11, 8.3, -3.4, "hearth-b"),
        # Upper clerestory roof turret & triangular roof dormers
        (950, 261, 15, 8, 7.9, -2.8, "hearth-c"),
        (933, 286, 11, 9, 6.7, -5.2, "hearth-a"),
        (1006, 292, 10, 9, 6.1, -1.4, "hearth-b"),
        (1030, 290, 9, 8, 7.5, -2.1, "hearth-c"),
        # Right flank timber wall row of 6 glowing vertical windows
        (935, 332, 9, 11, 5.3, -1.1, "hearth-b"),
        (946, 332, 9, 11, 7.1, -3.9, "hearth-c"),
        (956, 332, 9, 11, 6.3, -0.5, "hearth-a"),
        (965, 332, 9, 11, 5.9, -2.3, "hearth-b"),
        (974, 332, 9, 11, 6.5, -4.7, "hearth-c"),
        (982, 332, 9, 11, 7.3, -1.9, "hearth-a"),
        # Right side gable window, arched doorway & far-right porch slots
        (1006, 332, 10, 11, 6.7, -3.1, "hearth-b"),
        (1018, 333, 14, 17, 5.9, -0.9, "hearth-a"),
        (1044, 332, 10, 9, 7.7, -4.3, "hearth-c"),
        # Lit village cottage windows & doorways below Meduseld
        (791, 507, 13, 11, 7.7, -3.1, "hearth-a"),
        (994, 537, 12, 10, 5.5, -0.9, "hearth-b"),
        (1096, 513, 15, 13, 6.9, -2.1, "hearth-a"),
        (1134, 512, 10, 9, 8.1, -4.5, "hearth-c"),
        (1182, 554, 16, 15, 6.3, -1.6, "hearth-b"),
        (1238, 509, 13, 11, 7.1, -3.7, "hearth-a"),
        (1304, 509, 12, 10, 6.5, -2.4, "hearth-c"),
    ]
    return "\n        ".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#hearthHalo)" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for cx, cy, rx, ry, dur, delay, cls in windows
    )


def build_gate_braziers() -> str:
    """Flickering fire braziers flanking the palisade gates and Meduseld terrace/porch with ground-light pools."""
    # (cx, cy, r_halo, rx_core, ry_core, h_dur, h_del, c_dur, c_del)
    braziers = [
        (727, 409, 26, 3.8, 5.2, 1.93, -0.41, 1.57, -0.83),   # Left palisade gate - left torch
        (768, 413, 26, 3.8, 5.2, 2.27, -1.19, 1.79, -0.37),   # Left palisade gate - right torch
        (1032, 427, 32, 4.4, 6.0, 2.11, -0.73, 1.63, -1.11),  # Main right gate - left brazier
        (1083, 428, 30, 4.2, 5.8, 2.41, -1.53, 1.87, -0.61),  # Main right gate - right brazier
        (803, 342, 16, 2.6, 3.6, 1.73, -0.29, 1.49, -0.97),   # Meduseld left terrace brazier
        (837, 341, 13, 2.2, 3.0, 2.33, -1.07, 1.97, -0.53),   # Meduseld stair left porch torch
        (868, 339, 11, 2.0, 2.8, 1.89, -0.67, 1.67, -1.23),   # Meduseld stair center porch torch
        (902, 337, 14, 2.3, 3.2, 2.17, -1.41, 1.81, -0.49),   # Meduseld right pillar terrace torch
    ]
    # Pulsing warm amber ground-light pools beneath the 4 palisade gate braziers
    ground_pools = [
        (727, 423, 24, 7, 1.93, -0.41),
        (768, 427, 24, 7, 2.27, -1.19),
        (1032, 444, 34, 10, 2.11, -0.73),
        (1083, 445, 32, 9, 2.41, -1.53),
    ]
    pools = [
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#brazierGroundPool)" '
        f'class="brazier-pool-flicker" style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s"/>'
        for cx, cy, rx, ry, dur, delay in ground_pools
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
        f'<g id="brazier-ground-pools">\n        ' + "\n        ".join(pools) + "\n      </g>\n"
        f'      <g id="brazier-halos">\n        ' + "\n        ".join(halos) + "\n      </g>\n"
        f'      <g id="brazier-cores" filter="url(#blurTight)">\n        ' + "\n        ".join(cores) + "\n      </g>"
    )


def build_brazier_embers(is_home: bool) -> str:
    """14 warm orange-gold embers drifting upward and rightward from gate braziers and Meduseld terrace torches."""
    op = "0.94" if is_home else "0.56"
    # (x, y, r, color, dur, delay, cls)
    embers = [
        (726, 405, 1.4, "#ffd56b", 4.3, -0.5, "ember-rise-a"),
        (729, 404, 1.1, "#ff9e38", 5.7, -2.9, "ember-rise-b"),
        (767, 409, 1.3, "#ffc857", 4.9, -1.8, "ember-rise-b"),
        (770, 408, 1.1, "#ffae42", 6.1, -4.1, "ember-rise-a"),
        (1031, 423, 1.5, "#ffd975", 4.1, -1.1, "ember-rise-a"),
        (1034, 421, 1.2, "#ff9933", 5.3, -3.4, "ember-rise-b"),
        (1082, 424, 1.5, "#ffca5c", 4.7, -0.7, "ember-rise-b"),
        (1085, 422, 1.2, "#ffa63b", 5.9, -3.9, "ember-rise-a"),
        (802, 338, 1.1, "#ffd56b", 4.5, -1.6, "ember-rise-a"),
        (805, 337, 0.9, "#ffaa3d", 5.5, -3.2, "ember-rise-b"),
        (836, 338, 1.0, "#ffd266", 4.8, -2.3, "ember-rise-b"),
        (867, 336, 1.0, "#ffa238", 6.3, -4.7, "ember-rise-a"),
        (901, 334, 1.0, "#ffd56b", 5.1, -1.4, "ember-rise-a"),
        (904, 333, 0.9, "#ff9e38", 5.8, -3.6, "ember-rise-b"),
    ]
    inner = "\n        ".join(
        f'<g transform="translate({x},{y})">'
        f'<circle cx="0" cy="0" r="{r:.1f}" fill="{col}" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for x, y, r, col, dur, delay, cls in embers
    )
    return f'<g id="brazier-embers" opacity="{op}">\n        {inner}\n      </g>'


def build_night_chimney_smoke(is_home: bool) -> str:
    """Soft wind-swept night smoke plumes drifting up-and-right from Meduseld's roof vent and Day's 5 village cottages."""
    op = "0.80" if is_home else "0.46"
    # Meduseld central roof vent (942, 236) matching Day verbatim
    meduseld_puffs = [
        (942, 236, 10, 6.5, 13.7, -1.2, "night-smoke-a", "nightSmokeWarmGrad"),
        (944, 235, 12, 7.5, 13.7, -5.8, "night-smoke-b", "nightSmokeCoolGrad"),
        (941, 237, 11, 7.0, 13.7, -10.3, "night-smoke-a", "nightSmokeCoolGrad"),
    ]
    # 5 village cottages matching build_chimney_smoke() coordinates verbatim
    cottages = [
        (1116, 472, 9.0, 5.8, 11.3, -1.4),  # Right-mid cottage (painted smoke plume)
        (884, 476, 8.0, 5.2, 12.7, -3.8),   # Upper village cottage
        (786, 514, 8.5, 5.5, 14.3, -2.1),   # Left foreground cottage
        (952, 548, 9.0, 5.8, 13.1, -5.2),   # Center foreground cottage
        (1198, 524, 8.5, 5.5, 15.1, -0.9),  # Right foreground cottage
    ]
    all_puffs = list(meduseld_puffs)
    for cx, cy, rx, ry, dur, d0 in cottages:
        all_puffs.append((cx, cy, rx, ry, dur, d0, "night-smoke-a", "nightSmokeWarmGrad"))
        all_puffs.append((cx + 1, cy - 1, rx * 1.12, ry * 1.1, dur, d0 - dur / 3.0, "night-smoke-b", "nightSmokeCoolGrad"))
        all_puffs.append((cx - 1, cy, rx * 1.05, ry * 1.05, dur, d0 - 2.0 * dur / 3.0, "night-smoke-a", "nightSmokeCoolGrad"))
    inner = "\n        ".join(
        f'<g transform="translate({x},{y})">'
        f'<ellipse cx="0" cy="0" rx="{rx:.1f}" ry="{ry:.1f}" fill="url(#{grad})" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for x, y, rx, ry, dur, delay, cls, grad in all_puffs
    )
    return f'<g id="night-chimney-smoke" opacity="{op}">\n        {inner}\n      </g>'


def build_night_river_shimmer(is_home: bool) -> str:
    """Subtle cool moonlit silver shimmer glints drifting along Day's winding left-valley river."""
    op = "0.80" if is_home else "0.44"
    ribbons = [
        ("M 268 548 Q 308 538 354 529", 0.9, "6 18 4 22", 19.3, -3.1, "night-river-a", "#d6e9ff"),
        ("M 421 500 Q 438 506 456 509", 0.8, "5 16 3 20", 23.7, -9.4, "night-river-b", "#bdd8fa"),
        ("M 421 498 Q 439 492 462 489", 0.75, "4 14", 17.9, -6.2, "night-river-a", "#cee3ff"),
    ]
    inner = "\n        ".join(
        f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" '
        f'stroke-dasharray="{dash}" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for d, sw, dash, dur, delay, cls, col in ribbons
    )
    return f'<g id="night-river-shimmer" opacity="{op}">\n        {inner}\n      </g>'


def build_night_torch_patrol() -> str:
    """Subtle silhouetted guard/rider carrying a glowing torch along Day's lower-right road to the right gate and Meduseld."""
    return (
        '<g class="night-patrol-path">\n'
        '        <g class="patrol-bob">\n'
        '          <path d="M -4 2.5 L -2.2 -0.8 L 0.8 -1.2 L 3.0 -2.4 L 4.2 -1.8 L 3.2 -0.5 L 1.8 0.8 '
        'L 2.6 3.2 L 1.6 3.2 L 0.8 1.2 L -1.5 1.2 L -2.3 3.2 L -3.3 3.2 L -2.6 1.0 Z" fill="#121824" opacity="0.88"/>\n'
        '          <path d="M -0.8 -1.0 L 0.2 -4.2 L 1.4 -4.0 L 1.0 -1.0 Z" fill="#0e131e" opacity="0.90"/>\n'
        '          <circle cx="2.6" cy="-4.6" r="16" fill="url(#patrolTorchHalo)" class="brazier-halo-flicker" '
        'style="animation-duration:1.83s;animation-delay:-0.5s;mix-blend-mode:screen"/>\n'
        '          <circle cx="2.6" cy="-4.6" r="1.8" fill="#fff5cc" style="mix-blend-mode:screen"/>\n'
        "        </g>\n"
        "      </g>"
    )


def build_snow_peak_sheen(is_home: bool) -> str:
    """Gentle breathing silver-blue moonlight highlights along Day's 5 snowy White Mountains summits."""
    op = "0.86" if is_home else "0.52"
    # (cx, cy, rx, ry, rot, dur, delay)
    peaks = [
        (856, 88, 52, 22, -16, 17.3, -3.1),    # Towering central peak behind Meduseld
        (728, 154, 44, 16, -24, 21.7, -9.4),   # Left glacier shoulder
        (612, 178, 40, 15, -22, 19.9, -12.8),  # Mid-left dark-rock snow peak
        (292, 214, 42, 15, -20, 23.3, -6.2),   # Far-left snow peak
        (1225, 152, 46, 16, -18, 25.1, -15.6), # Right snow peak
    ]
    inner = "\n        ".join(
        f'<g transform="translate({cx},{cy}) rotate({rot})">'
        f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="url(#snowSheenGrad)" class="snow-sheen" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for cx, cy, rx, ry, rot, dur, delay in peaks
    )
    return f'<g id="snow-peak-sheen" opacity="{op}">\n        {inner}\n      </g>'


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
    """Moonlit mist ribbons drifting across the left valley floor, winding river, and alpine ridges."""
    op = "0.86" if is_home else "0.48"
    wisps = [
        (295, 488, 210, 28, 67.3, -44.6),  # Left valley floor mist hugging the river bend
        (415, 470, 185, 24, 53.7, -22.5),  # Mid-valley mist ribbon above river S-bend
        (185, 515, 165, 22, 59.1, -31.8),  # Lower-left valley mist trailing behind ridge
        (1225, 415, 155, 24, 57.1, -19.2), # Far-right alpine valley mist
        (285, 290, 150, 20, 47.3, -12.4),  # High moonlit mist ribbon off far-left snow ridge
    ]
    inner = "\n        ".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#alpineMistGrad)" '
        f'class="mist-drift" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for cx, cy, rx, ry, dur, delay in wisps
    )
    return f'<g id="alpine-mist" opacity="{op}">\n        {inner}\n      </g>'


def build_night_grass_wind(is_home: bool) -> str:
    """Subtle moonlit grass wind-waves aligned to Day's plains sweeping below Edoras."""
    op = "0.62" if is_home else "0.36"
    # (cx, cy, rx, ry, rot_deg, dur, delay, cls)
    waves = [
        (220, 625, 195, 26, -6, 19.7, -3.1, "night-grass-a"),
        (480, 668, 230, 30, -4, 23.9, -11.4, "night-grass-b"),
        (720, 695, 205, 26, -2, 28.3, -17.2, "night-grass-a"),
        (890, 650, 185, 24, 1, 21.3, -6.8, "night-grass-b"),
        (1060, 672, 185, 24, 3, 25.1, -9.4, "night-grass-b"),
        (360, 565, 165, 20, -8, 26.1, -14.1, "night-grass-a"),
    ]
    inner = "\n        ".join(
        f'<g transform="translate({cx},{cy}) rotate({rot})">'
        f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="url(#nightGrassWaveGrad)" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for cx, cy, rx, ry, rot, dur, delay, cls in waves
    )
    return f'<g id="night-grass-wind" opacity="{op}" style="mix-blend-mode:soft-light">\n        {inner}\n      </g>'


def build_night_banner(calm_attr: str = "") -> str:
    """Subtle dark-silhouette Rohan standards with faint moonlit/hearth rim anchored to Day's painted flagpoles."""
    banners = [
        (1009, 220, 1.68, 7, 2.83, -0.90),  # Main Meduseld flagpole
        (775, 322, 0.90, 9, 3.13, -1.14),   # Left terrace flagpole
    ]
    out = []
    for x, y, sc, rot, dur, delay in banners:
        out.append(
            f'      <g transform="translate({x},{y}) rotate({rot}) scale({sc:.2f})">\n'
            f'        <g class="night-banner-wave" style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s">\n'
            f'          <path d="M 0 0 Q 11 1.8 25.0 1.4 L 20.4 6.2 L 24.4 10.6 Q 11 11.4 0 11.0 Z" fill="url(#nightBannerCloth)"/>\n'
            f'          <path d="M 0.6 4.6 Q 10.5 5.9 20.4 5.8 L 19.6 6.9 Q 10.2 7.1 0.6 5.9 Z" fill="#9aa884" opacity="0.18"/>\n'
            f'          <path d="M 0.5 10.8 Q 11 11.2 24.2 10.5" fill="none" stroke="#e8b860" stroke-width="0.4" stroke-opacity="0.38"/>\n'
            f'          <path d="M 0.4 0.3 L 0.4 10.8" fill="none" stroke="#c8dcf2" stroke-width="0.38" stroke-opacity="0.30"/>\n'
            f"        </g>\n"
            f"      </g>"
        )
    return (
        f'<g id="night-meduseld-banner"{calm_attr} opacity="0.88">\n'
        + "\n".join(out)
        + "\n    </g>"
    )


# ---------------------------------------------------------------------------
# LIGHT MODE ELEMENT BUILDERS (edoras-day-base.jpg, 1344x756)
# ---------------------------------------------------------------------------


def build_alpine_sunbeams(is_home: bool) -> str:
    """3 feathered golden sunbeams slanting diagonally from upper-left across the valley and Meduseld's roof."""
    op = "0.78" if is_home else "0.42"
    # Multi-layer feathered beams (outer soft sheath + inner warm core) plus gentle Gaussian blur
    beams = [
        (
            "M 110 -10 L 365 -10 L 795 555 L 485 555 Z",
            "M 165 -10 L 315 -10 L 710 535 L 545 535 Z",
            23.0, -4.2, "sunbeam-a",
        ),
        (
            "M 340 -10 L 575 -10 L 1085 435 L 805 435 Z",
            "M 395 -10 L 525 -10 L 1005 420 L 865 420 Z",
            31.0, -13.7, "sunbeam-b",
        ),
        (
            "M -15 20 L 195 -10 L 515 575 L 235 575 Z",
            "M 30 12 L 150 -10 L 445 555 L 295 555 Z",
            37.0, -21.4, "sunbeam-a",
        ),
    ]
    inner = "\n        ".join(
        f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
        f'<path d="{d_outer}" fill="url(#sunbeamGrad)" opacity="0.46"/>'
        f'<path d="{d_inner}" fill="url(#sunbeamGrad)" opacity="0.54"/>'
        f"</g>"
        for d_outer, d_inner, dur, delay, cls in beams
    )
    return f'<g id="alpine-sunbeams" opacity="{op}" filter="url(#sunbeamFeather)">\n        {inner}\n      </g>'


def build_meduseld_roof_shimmer(is_home: bool) -> str:
    """Warm golden sunlit sheen pulsing softly across Meduseld's roof ridge and gables."""
    op = "0.88" if is_home else "0.48"
    # (cx, cy, rx, ry, rot, dur, delay)
    patches = [
        (858, 272, 34, 14, -18, 13.1, -2.4),  # Front gable golden roof
        (936, 254, 40, 12, 8, 17.3, -7.8),    # Upper clerestory ridge
        (966, 286, 46, 14, 14, 15.7, -11.2),  # Right main thatched slope
        (1018, 294, 28, 11, 20, 19.1, -5.3),  # Right side gable
    ]
    inner = "\n        ".join(
        f'<g transform="translate({cx},{cy}) rotate({rot})">'
        f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="url(#roofShimmerGrad)" class="roof-shimmer" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for cx, cy, rx, ry, rot, dur, delay in patches
    )
    return f'<g id="meduseld-roof-shimmer" opacity="{op}">\n        {inner}\n      </g>'


def build_valley_river_shimmer(is_home: bool) -> str:
    """Subtle sunlit water dash-glints drifting calmly along the winding left-valley river."""
    op = "0.84" if is_home else "0.44"
    # Thin curved strokes following the painted river bends with slow dashoffset shimmer
    ribbons = [
        ("M 268 549 Q 312 539 362 527", 0.9, "6 18 4 22", 19.3, -3.1, "river-flow-a", "#e4f6fa"),
        ("M 378 521 Q 418 511 458 500", 0.8, "5 16 3 20", 23.7, -9.4, "river-flow-b", "#d2f0f6"),
        ("M 416 497 Q 432 492 448 488", 0.75, "4 14", 17.9, -6.2, "river-flow-a", "#dcf4f8"),
    ]
    inner = "\n        ".join(
        f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" '
        f'stroke-dasharray="{dash}" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for d, sw, dash, dur, delay, cls, col in ribbons
    )
    return f'<g id="valley-river-shimmer" opacity="{op}">\n        {inner}\n      </g>'


def build_meadow_motes(is_home: bool) -> str:
    """12 sunlit warm-gold windborne pollen/seed motes with soft halos sweeping rightward across the golden plains."""
    op = "0.84" if is_home else "0.46"
    # (x, y, r, color, dur, delay, cls)
    motes = [
        (115, 588, 1.5, "#fff2bd", 13.7, -2.1, "mote-drift-a"),
        (228, 638, 1.3, "#ffe494", 17.3, -8.4, "mote-drift-b"),
        (342, 594, 1.6, "#fff6cc", 15.1, -5.6, "mote-drift-a"),
        (438, 672, 1.2, "#ffe084", 19.7, -12.3, "mote-drift-b"),
        (548, 620, 1.5, "#fff2bd", 14.3, -3.9, "mote-drift-a"),
        (646, 686, 1.3, "#ffe699", 16.9, -10.8, "mote-drift-b"),
        (752, 648, 1.5, "#fff4c4", 12.7, -1.5, "mote-drift-a"),
        (856, 612, 1.2, "#ffdf80", 18.1, -14.2, "mote-drift-b"),
        (968, 668, 1.5, "#fff2bd", 15.7, -6.7, "mote-drift-a"),
        (1078, 634, 1.3, "#ffe494", 13.1, -9.5, "mote-drift-b"),
        (312, 696, 1.4, "#fff5c8", 16.3, -4.4, "mote-drift-a"),
        (590, 566, 1.2, "#ffe8a3", 19.1, -11.9, "mote-drift-b"),
    ]
    inner = "\n        ".join(
        f'<g transform="translate({x},{y})">'
        f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
        f'<circle cx="0" cy="0" r="{r * 2.4:.1f}" fill="{col}" opacity="0.25"/>'
        f'<circle cx="0" cy="0" r="{r:.1f}" fill="{col}"/>'
        f"</g></g>"
        for x, y, r, col, dur, delay, cls in motes
    )
    return f'<g id="meadow-motes" opacity="{op}">\n        {inner}\n      </g>'


def build_mountain_spindrift(is_home: bool) -> str:
    """Powdery alpine snow spindrift whipping briskly off the snow-capped White Mountain peaks in the wind."""
    op = "0.98" if is_home else "0.92"
    # Exact snowy summits from edoras-day-base.jpg: (x, y, rx, ry, rot_deg, dur, delay, cls)
    plumes = [
        # Main towering central peak behind Meduseld (856, 88)
        (856, 88, 76, 10.5, -9, 7.1, -1.1, "spindrift-a"),
        (860, 92, 88, 12.0, -7, 8.9, -4.3, "spindrift-b"),
        (854, 86, 64, 8.8, -11, 8.3, -6.5, "spindrift-a"),
        # Left glacier shoulder (728, 154)
        (728, 154, 64, 9.0, -8, 7.7, -2.1, "spindrift-b"),
        (732, 157, 74, 10.2, -6, 9.5, -5.8, "spindrift-a"),
        # Mid-left dark-rock snow peak (612, 178) — high contrast against blue sky
        (612, 178, 66, 9.2, -9, 7.3, -0.8, "spindrift-a"),
        (616, 181, 78, 10.6, -7, 9.1, -4.7, "spindrift-b"),
        # Far-left snow peak (292, 214)
        (292, 214, 58, 8.2, -7, 8.1, -3.2, "spindrift-a"),
        (296, 217, 68, 9.4, -5, 9.7, -7.1, "spindrift-b"),
        # Right snow peak (1225, 152)
        (1225, 152, 68, 9.4, -8, 7.5, -1.7, "spindrift-b"),
        (1229, 155, 78, 10.8, -6, 9.3, -5.4, "spindrift-a"),
    ]
    inner = "\n        ".join(
        f'<g transform="translate({x},{y}) rotate({rot})">'
        f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="url(#spindriftGrad)" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for x, y, rx, ry, rot, dur, delay, cls in plumes
    )
    return f'<g id="alpine-spindrift" opacity="{op}">\n        {inner}\n      </g>'


def build_chimney_smoke(is_home: bool) -> str:
    """Soft wind-swept hearth smoke rising from Meduseld's main roof vent and 5 village cottages."""
    op = "0.94" if is_home else "0.58"
    calm_attr = "" if is_home else ' class="calm-hide"'
    # Meduseld central roof vent (942, 236)
    meduseld_puffs = [
        (942, 236, 11, 7.0, 13.7, -1.2, "smoke-rise-a"),
        (944, 235, 13, 8.0, 13.7, -5.8, "smoke-rise-b"),
        (941, 237, 12, 7.5, 13.7, -10.3, "smoke-rise-a"),
    ]
    # 5 foreground/midground village cottages (3 staggered puffs each on coprime cycles)
    cottages = [
        (1116, 472, 9.5, 6.0, 11.3, -1.4),  # Right-mid cottage (painted smoke plume)
        (884, 476, 8.5, 5.5, 12.7, -3.8),   # Upper village cottage
        (786, 514, 9.0, 5.8, 14.3, -2.1),   # Left foreground cottage
        (952, 548, 9.5, 6.2, 13.1, -5.2),   # Center foreground cottage
        (1198, 524, 9.0, 5.8, 15.1, -0.9),  # Right foreground cottage
    ]
    cottage_puffs = []
    for cx, cy, rx, ry, dur, d0 in cottages:
        cottage_puffs.append((cx, cy, rx, ry, dur, d0, "smoke-rise-a"))
        cottage_puffs.append((cx + 1, cy - 1, rx * 1.12, ry * 1.1, dur, d0 - dur / 3.0, "smoke-rise-b"))
        cottage_puffs.append((cx - 1, cy, rx * 1.05, ry * 1.05, dur, d0 - 2.0 * dur / 3.0, "smoke-rise-a"))

    def fmt_puffs(puffs: list) -> str:
        return "\n        ".join(
            f'<g transform="translate({x},{y})">'
            f'<ellipse cx="0" cy="0" rx="{rx:.1f}" ry="{ry:.1f}" fill="url(#chimneySmokeGrad)" class="{cls}" '
            f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
            f"</g>"
            for x, y, rx, ry, dur, delay, cls in puffs
        )

    meduseld_xml = fmt_puffs(meduseld_puffs)
    cottage_xml = fmt_puffs(cottage_puffs)
    return (
        f'<g id="chimney-smoke" opacity="{op}">\n'
        f"        {meduseld_xml}\n"
        f'        <g id="cottage-chimney-smoke"{calm_attr}>\n'
        f"        {cottage_xml}\n"
        f"        </g>\n"
        f"      </g>"
    )


def build_grass_wind_waves(is_home: bool) -> str:
    """Rippling golden grass wind-waves sweeping across the sunlit Rohan hills."""
    op = "0.96" if is_home else "0.56"
    # (cx, cy, rx, ry, rot_deg, dur, delay, cls)
    waves = [
        (220, 625, 195, 26, -6, 14.3, -3.4, "grass-wave-a"),
        (480, 668, 230, 30, -4, 17.7, -9.2, "grass-wave-b"),
        (720, 695, 205, 26, -2, 21.1, -14.8, "grass-wave-a"),
        (890, 650, 185, 24, 1, 15.9, -5.2, "grass-wave-b"),
        (1060, 672, 185, 24, 3, 18.9, -7.6, "grass-wave-b"),
        (360, 565, 165, 20, -8, 19.3, -11.5, "grass-wave-a"),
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
    """Painterly, fold-shaded Rohan standards anchored cleanly to the two painted flagpoles (Home-only)."""
    # Only the two real painted flagpoles: main Meduseld standard (~1008-1052 x 212-240) and left terrace pole (775, 314).
    # (x, y, scale, dur, delay)
    banners = [
        (1008, 212, 1.92, 2.71, -0.31),  # Main Rohan standard above Meduseld (covers painted flag cleanly)
        (775, 314, 1.06, 3.13, -1.14),   # Left terrace standard on painted flagpole
    ]
    out = []
    for x, y, sc, dur, delay in banners:
        out.append(
            f'<g transform="translate({x},{y}) scale({sc:.2f})">'
            f'<g class="banner-wave" style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s">'
            f'<path d="M 0 0 L 24.5 2.4 L 20.8 7.8 L 25.0 13.8 L 0 12.6 Z" fill="url(#bannerClothGrad)" '
            f'stroke="#233620" stroke-width="0.35" stroke-opacity="0.55"/>'
            f'<path d="M 0.8 4.8 L 21.0 6.8 L 20.2 8.7 L 0.8 7.2 Z" fill="url(#bannerGoldGrad)" opacity="0.86"/>'
            f'<path d="M 0 0 L 24.5 2.4 L 20.8 7.8 L 25.0 13.8 L 0 12.6 Z" fill="url(#bannerFoldShade)" opacity="0.45"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


def build_road_riders() -> str:
    """Distant horse-rider silhouettes riding along Edoras's winding dirt road (Home-only)."""
    # Crisp distant silhouette of a horse & rider (~10x8 px at scale 1.0)
    rider_shape = (
        '<path d="M -5.0 2.0 L -3.0 -1.0 L 1.0 -1.5 L 3.5 -3.0 L 5.0 -2.5 L 4.0 -1.0 L 2.5 0.5 L 3.5 3.5 '
        'L 2.2 3.5 L 1.2 1.0 L -1.8 1.0 L -2.8 3.5 L -4.0 3.5 L -3.2 0.8 Z" fill="#362b21"/>'
        '<path d="M -1.0 -1.2 L 0.2 -4.8 L 1.6 -4.6 L 1.0 -1.2 Z" fill="#2b2219"/>'
    )
    # Two riders on coprime prime cycles (67s and 83s) following the lower-right winding road toward the gate
    return (
        f'<g class="rider-path-a" style="animation-duration:67s;animation-delay:-19s">'
        f"{rider_shape}</g>\n      "
        f'<g class="rider-path-b" style="animation-duration:83s;animation-delay:-53s">'
        f"{rider_shape}</g>"
    )


def build_mountain_hawks() -> str:
    """High soaring mountain hawks gliding across the open alpine sky with rare wingbeats (Home-only)."""
    # (x, y, scale, glide_dur, glide_delay, cls, flap_dur, flap_delay)
    hawks = [
        (210, 108, 0.92, 43.3, -6.4, "hawk-a", 6.7, -1.2),
        (258, 126, 0.76, 49.9, -19.2, "hawk-b", 7.9, -3.4),
        (515, 86, 0.72, 55.7, -31.8, "hawk-a", 8.9, -5.1),
        (1110, 92, 0.74, 61.3, -14.7, "hawk-b", 7.3, -2.6),
    ]
    out = []
    for x, y, sc, g_dur, g_del, cls, f_dur, f_del in hawks:
        out.append(
            f'<g transform="translate({x},{y}) scale({sc:.2f})">'
            f'<g class="{cls}" style="animation-duration:{g_dur:.1f}s;animation-delay:{g_del:.1f}s">'
            f'<path d="M -7.0 1.2 Q -3.5 -2.4 0 0 Q 3.5 -2.4 7.0 1.2" fill="none" stroke="#3c332a" '
            f'stroke-width="1.25" stroke-linecap="round" class="hawk-flap" '
            f'style="animation-duration:{f_dur:.2f}s;animation-delay:{f_del:.2f}s"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


def build_gondor_beacons_dark(calm_attr: str = "") -> str:
    """Rare distant 3-peak Beacons of Gondor chain aligned to Day's snowy summits across the White Mountains."""
    # (cx, cy, halo_r, core_r, snow_rx, snow_ry, cls, flicker_dur, flicker_delay)
    peaks = [
        (292, 214, 12, 1.5, 16, 6, "gondor-beacon-1", 4.3, -0.7),
        (612, 178, 15, 1.8, 19, 8, "gondor-beacon-2", 5.1, -2.1),
        (730, 159, 17, 2.0, 21, 8, "gondor-beacon-3", 3.7, -1.4),
    ]
    out = []
    for cx, cy, hr, cr, srx, sry, cls, fdur, fdel in peaks:
        out.append(
            f'<g class="{cls}">'
            f'<g transform="translate({cx},{cy})">'
            f'<ellipse cx="0" cy="4" rx="{srx}" ry="{sry}" fill="url(#beaconPeakGlow)" opacity="0.45"/>'
            f'<g class="beacon-flicker" style="animation-duration:{fdur:.1f}s;animation-delay:{fdel:.1f}s">'
            f'<circle cx="0" cy="0" r="{hr}" fill="url(#beaconPeakGlow)"/>'
            f'<circle cx="0" cy="0" r="{cr:.1f}" fill="#fff7dc"/>'
            f"</g></g></g>"
        )
    return f'\n      <g id="gondor-beacons"{calm_attr}>\n        ' + "\n        ".join(out) + "\n      </g>"


def build_gondor_beacons_light(calm_attr: str = "") -> str:
    """Subtle distant daytime beacon smoke wisps & faint ember pinpoints on the far left peaks."""
    # Far left snow peaks in light painting: (290, 215) and (610, 175)
    peaks = [
        (290, 215, 6.5, 4.0, 19.7, -3.2),
        (610, 175, 7.5, 4.5, 23.3, -11.4),
    ]
    out = []
    for cx, cy, rx, ry, dur, delay in peaks:
        out.append(
            f'<g transform="translate({cx},{cy})">'
            f'<circle cx="0" cy="0" r="1.4" fill="#ffae42" opacity="0.72"/>'
            f'<ellipse cx="0" cy="-2" rx="{rx}" ry="{ry}" fill="url(#chimneySmokeGrad)" class="smoke-rise-a" '
            f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
            f'<ellipse cx="1" cy="-2" rx="{rx * 1.15:.1f}" ry="{ry * 1.1:.1f}" fill="url(#chimneySmokeGrad)" class="smoke-rise-b" '
            f'style="animation-duration:{dur:.1f}s;animation-delay:{delay - dur / 2:.1f}s"/>'
            f"</g>"
        )
    return f'\n    <!-- 9. Distant Daytime Gondor Beacon Smoke on Far White Mountain Peaks -->\n    <g id="gondor-beacon-smoke"{calm_attr} opacity="0.58">\n      ' + "\n      ".join(out) + "\n    </g>"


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
        extra_fade = '<rect x="0" y="605" width="1344" height="151" fill="url(#homeBottomFade)"/>'
        surface_grad = f"""    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="38%" stop-color="{base_bg}" stop-opacity="0.46"/>
      <stop offset="64%" stop-color="{base_bg}" stop-opacity="0.88"/>
      <stop offset="75%" stop-color="{base_bg}" stop-opacity="1"/>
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
        embers_xml = build_brazier_embers(is_home)
        night_smoke_xml = build_night_chimney_smoke(is_home)
        night_river_xml = build_night_river_shimmer(is_home)
        snow_sheen_xml = build_snow_peak_sheen(is_home)
        stars_xml = build_alpine_stars()
        mist_xml = build_alpine_mist(is_home)
        night_grass_xml = build_night_grass_wind(is_home)

        hearth_op = "0.96" if is_home else "0.58"
        brazier_op = "1" if is_home else "0.68"
        stars_op = "0.94" if is_home else "0.58"
        night_cloud_op = "0.94" if is_home else "0.58"

        defs_mode = """    <filter id="blurTight" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.5"/>
    </filter>
    <filter id="nightCloudFilter" x="-25%" y="-35%" width="150%" height="170%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.010 0.020" numOctaves="2" seed="17" result="rawNoise"/>
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                2.8 0 0 0 -0.82" result="cloudAlpha"/>
      <feComposite in="SourceGraphic" in2="cloudAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="2.0"/>
    </filter>

    <!-- White Mountains Skyline Mask (verbatim Day skyline: stars and moonlit clouds stay cleanly behind peaks) -->
    <mask id="mountainSkyMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="756">
      <rect x="0" y="0" width="1344" height="756" fill="#000000"/>
      <path d="M 0 0 L 1344 0 L 1344 185 L 1305 182 L 1225 152 L 1140 185 L 1040 200 L 965 145 L 855 88 L 735 152 L 695 195 L 610 175 L 470 238 L 395 300 L 290 215 L 175 260 L 75 265 L 0 285 Z"
            fill="#ffffff"/>
    </mask>

    <!-- Cool Midnight Terrain Glaze (pulls grassy valley/foreground y≈380..756 into rich moonlit indigo before warm glows) -->
    <linearGradient id="nightTerrainGlaze" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="49%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="58%" stop-color="#4a678e" stop-opacity="0.50"/>
      <stop offset="76%" stop-color="#354f74" stop-opacity="0.64"/>
      <stop offset="100%" stop-color="#243959" stop-opacity="0.74"/>
    </linearGradient>

    <!-- Night Moonlit Clouds, Snow Sheen, Alpine Mist, Moonlit Grass, Chimney Smoke, Hearth & Brazier Gradients -->
    <radialGradient id="nightCloudGrad" cx="50%" cy="46%" r="50%">
      <stop offset="0%" stop-color="#a8c6ed" stop-opacity="0.50"/>
      <stop offset="54%" stop-color="#6e90c2" stop-opacity="0.26"/>
      <stop offset="84%" stop-color="#3e5c8a" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#223554" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="nightGrassWaveGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#9fb4d8" stop-opacity="0.16"/>
      <stop offset="55%" stop-color="#7c96bf" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#4e6688" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="nightBannerCloth" x1="0%" y1="0%" x2="100%" y2="15%">
      <stop offset="0%" stop-color="#1f3128"/>
      <stop offset="45%" stop-color="#17241e"/>
      <stop offset="78%" stop-color="#1e2f26"/>
      <stop offset="100%" stop-color="#131e19"/>
    </linearGradient>
    <radialGradient id="snowSheenGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#d8ecff" stop-opacity="0.28"/>
      <stop offset="52%" stop-color="#9ec2eb" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#5d82b0" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="alpineMistGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#bdd2f0" stop-opacity="0.22"/>
      <stop offset="58%" stop-color="#7c98c2" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#334866" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="nightSmokeWarmGrad" cx="50%" cy="55%" r="50%">
      <stop offset="0%" stop-color="#f2b86e" stop-opacity="0.34"/>
      <stop offset="52%" stop-color="#b8987c" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#687a96" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="nightSmokeCoolGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#c6d8f0" stop-opacity="0.30"/>
      <stop offset="54%" stop-color="#8ba4c7" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#4e6688" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hearthHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffd580" stop-opacity="0.66"/>
      <stop offset="46%" stop-color="#ec8e28" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#8c3208" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="brazierGroundPool" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffba52" stop-opacity="0.54"/>
      <stop offset="48%" stop-color="#e06b18" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#6e1e04" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="brazierHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffd878" stop-opacity="0.92"/>
      <stop offset="34%" stop-color="#f2761d" stop-opacity="0.50"/>
      <stop offset="70%" stop-color="#a82806" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#5e0e02" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="brazierCore" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff8da" stop-opacity="1"/>
      <stop offset="50%" stop-color="#ffb842" stop-opacity="0.94"/>
      <stop offset="100%" stop-color="#e34d0e" stop-opacity="0.32"/>
    </radialGradient>
    <radialGradient id="beaconPeakGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4cc" stop-opacity="0.96"/>
      <stop offset="28%" stop-color="#ff9929" stop-opacity="0.62"/>
      <stop offset="64%" stop-color="#b83206" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#5e1202" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="patrolTorchHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffe494" stop-opacity="0.88"/>
      <stop offset="42%" stop-color="#f08222" stop-opacity="0.40"/>
      <stop offset="100%" stop-color="#7a2406" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="shootingStarTail" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#f4f9ff" stop-opacity="0.90"/>
      <stop offset="32%" stop-color="#c8e2ff" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#8eb8eb" stop-opacity="0"/>
    </linearGradient>"""

        calm_attr = "" if is_home else ' class="calm-hide"'
        patrol_xml = build_night_torch_patrol()
        night_banner_xml = build_night_banner(calm_attr)
        beacons_dark_xml = build_gondor_beacons_dark(calm_attr)
        night_hero_css = """    /* Rare Distant Beacons of Gondor Igniting Across the White Mountains (131s cycle) */
    @keyframes gondorBeacon1 {
      0%, 36% { opacity: 0; }
      39% { opacity: 0.92; }
      84% { opacity: 0.88; }
      91%, 100% { opacity: 0; }
    }
    @keyframes gondorBeacon2 {
      0%, 41% { opacity: 0; }
      44% { opacity: 0.96; }
      86% { opacity: 0.92; }
      93%, 100% { opacity: 0; }
    }
    @keyframes gondorBeacon3 {
      0%, 46% { opacity: 0; }
      49% { opacity: 1.00; }
      88% { opacity: 0.95; }
      95%, 100% { opacity: 0; }
    }
    @keyframes beaconFlicker {
      0%, 100% { transform: scale(0.96); opacity: 0.88; }
      34% { transform: scale(1.04); opacity: 1.00; }
      68% { transform: scale(0.98); opacity: 0.92; }
    }
    .gondor-beacon-1 { animation: gondorBeacon1 131s ease-in-out infinite -46s; }
    .gondor-beacon-2 { animation: gondorBeacon2 131s ease-in-out infinite -46s; }
    .gondor-beacon-3 { animation: gondorBeacon3 131s ease-in-out infinite -46s; }
    .beacon-flicker { transform-box: fill-box; transform-origin: center; animation: beaconFlicker 4.3s ease-in-out infinite; }
    /* Rare Faint Shooting Star Above the White Mountains (71s cycle, desynced from patrol) */
    @keyframes shootingStar {
      0%, 16.0% { transform: translate(0px, 0px); opacity: 0; }
      16.4% { transform: translate(-36px, 13px); opacity: 0.76; }
      17.2% { transform: translate(-126px, 46px); opacity: 0.56; }
      17.8%, 100% { transform: translate(-182px, 66px); opacity: 0; }
    }
    /* Night Watch Torch Patrol along Day's lower-right road through the right gate up toward Meduseld (53s cycle) */
    @keyframes nightPatrolPath {
      0% { transform: translate(948px, 612px) scale(0.94); opacity: 0; }
      10% { transform: translate(1012px, 590px) scale(0.91); opacity: 0.94; }
      22% { transform: translate(1046px, 566px) scale(0.88); opacity: 0.96; }
      35% { transform: translate(1034px, 538px) scale(0.82); opacity: 0.96; }
      50% { transform: translate(988px, 504px) scale(0.76); opacity: 0.95; }
      64% { transform: translate(1036px, 466px) scale(0.72); opacity: 0.92; }
      74% { transform: translate(1058px, 434px) scale(0.68); opacity: 0.84; }
      80% { transform: translate(1038px, 416px) scale(0.64); opacity: 0; }
      84% { transform: translate(944px, 386px) scale(0.62); opacity: 0; }
      89% { transform: translate(964px, 379px) scale(0.60); opacity: 0.82; }
      95% { transform: translate(988px, 370px) scale(0.58); opacity: 0.72; }
      100% { transform: translate(1006px, 363px) scale(0.56); opacity: 0; }
    }
    @keyframes patrolBob {
      0%, 100% { transform: translateY(0px); }
      50% { transform: translateY(-0.9px); }
    }
    @keyframes nightBannerWave {
      0%, 100% { transform: skewY(-1deg) scaleX(1.00); }
      40% { transform: skewY(3.5deg) scaleX(0.95); }
      74% { transform: skewY(1.2deg) scaleX(0.99); }
    }
    .shooting-star-streak { animation: shootingStar 71s linear infinite -7s; }
    .night-patrol-path { animation: nightPatrolPath 53s linear infinite -2s; }
    .patrol-bob { animation: patrolBob 0.95s ease-in-out infinite; }
    .night-banner-wave { transform-box: fill-box; transform-origin: left center; animation: nightBannerWave 2.83s ease-in-out infinite; }"""
        shooting_star_xml = f"""
        <!-- Rare faint shooting star above the White Mountains -->
        <g id="shooting-star"{calm_attr} opacity="0.62">
          <g transform="translate(540,62)">
            <g class="shooting-star-streak">
              <line x1="0" y1="0" x2="60" y2="-22" stroke="url(#shootingStarTail)" stroke-width="1.3" stroke-linecap="round"/>
              <circle cx="0" cy="0" r="1.4" fill="#f7fbff"/>
            </g>
          </g>
        </g>"""
        night_hero_fx = f"""
    <!-- 6. Night Watch Torch Patrol on the Winding Road -->
    <g id="night-torch-patrol"{calm_attr}>
      {patrol_xml}
    </g>

    <!-- 7. Subtle Dark-Silhouette Banner on Meduseld -->
    {night_banner_xml}"""
        night_reduced_hero = """
      .shooting-star-streak, .night-patrol-path { opacity: 0; display: none; }
      .night-banner-wave { transform: none; }
      .gondor-beacon-1, .gondor-beacon-2, .gondor-beacon-3 { opacity: 0.86; }
      .beacon-flicker { opacity: 0.92; transform: none; }"""

        style_mode = f"""    /* Alpine Stars, Moonlit Clouds, Snow Sheen, Mist, Grass Wind, Smoke, Embers, Firelight and Braziers */
    @keyframes nightCloudFloat {{
      0% {{ transform: translateX(-320px); opacity: 0; }}
      12% {{ opacity: 0.92; }}
      86% {{ opacity: 0.92; }}
      100% {{ transform: translateX(1260px); opacity: 0; }}
    }}
    @keyframes nightGrassA {{
      0% {{ transform: translateX(-110px) scaleX(0.92); opacity: 0; }}
      22% {{ opacity: 0.90; }}
      76% {{ opacity: 0.76; }}
      100% {{ transform: translateX(150px) scaleX(1.08); opacity: 0; }}
    }}
    @keyframes nightGrassB {{
      0% {{ transform: translateX(-95px) scaleX(0.94); opacity: 0; }}
      26% {{ opacity: 0.84; }}
      72% {{ opacity: 0.72; }}
      100% {{ transform: translateX(140px) scaleX(1.06); opacity: 0; }}
    }}
    @keyframes snowSheen {{
      0%, 100% {{ opacity: 0.36; }}
      48% {{ opacity: 0.94; }}
    }}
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
      0%, 100% {{ transform: translate(-36px, 3px); opacity: 0.48; }}
      50% {{ transform: translate(44px, -5px); opacity: 0.92; }}
    }}
    @keyframes nightSmokeA {{
      0% {{ transform: translate(0px, 0px) scale(0.55); opacity: 0; }}
      16% {{ transform: translate(12px, -8px) scale(0.86); opacity: 0.74; }}
      48% {{ transform: translate(32px, -21px) scale(1.28); opacity: 0.50; }}
      78% {{ transform: translate(50px, -31px) scale(1.70); opacity: 0.22; }}
      100% {{ transform: translate(66px, -38px) scale(2.05); opacity: 0; }}
    }}
    @keyframes nightSmokeB {{
      0% {{ transform: translate(0px, 0px) scale(0.50); opacity: 0; }}
      18% {{ transform: translate(14px, -7px) scale(0.88); opacity: 0.70; }}
      52% {{ transform: translate(35px, -19px) scale(1.32); opacity: 0.46; }}
      80% {{ transform: translate(54px, -29px) scale(1.75); opacity: 0.20; }}
      100% {{ transform: translate(70px, -36px) scale(2.10); opacity: 0; }}
    }}
    @keyframes nightRiverFlowA {{
      0% {{ stroke-dashoffset: 0; opacity: 0.20; }}
      48% {{ stroke-dashoffset: -25; opacity: 0.36; }}
      100% {{ stroke-dashoffset: -50; opacity: 0.20; }}
    }}
    @keyframes nightRiverFlowB {{
      0% {{ stroke-dashoffset: 0; opacity: 0.26; }}
      52% {{ stroke-dashoffset: -22; opacity: 0.14; }}
      100% {{ stroke-dashoffset: -44; opacity: 0.26; }}
    }}
    @keyframes emberRiseA {{
      0% {{ transform: translate(0px, 0px) scale(0.75); opacity: 0; }}
      14% {{ transform: translate(5px, -8px) scale(1.05); opacity: 0.96; }}
      46% {{ transform: translate(14px, -22px) scale(0.92); opacity: 0.78; }}
      78% {{ transform: translate(24px, -36px) scale(0.68); opacity: 0.36; }}
      100% {{ transform: translate(34px, -48px) scale(0.40); opacity: 0; }}
    }}
    @keyframes emberRiseB {{
      0% {{ transform: translate(0px, 0px) scale(0.70); opacity: 0; }}
      16% {{ transform: translate(3px, -9px) scale(1.00); opacity: 0.92; }}
      50% {{ transform: translate(12px, -25px) scale(0.86); opacity: 0.72; }}
      80% {{ transform: translate(20px, -40px) scale(0.62); opacity: 0.30; }}
      100% {{ transform: translate(28px, -54px) scale(0.35); opacity: 0; }}
    }}
    @keyframes hearthA {{
      0%, 100% {{ opacity: 0.64; }}
      28% {{ opacity: 1.00; }}
      56% {{ opacity: 0.74; }}
      82% {{ opacity: 0.94; }}
    }}
    @keyframes hearthB {{
      0%, 100% {{ opacity: 0.88; }}
      22% {{ opacity: 0.60; }}
      52% {{ opacity: 1.00; }}
      78% {{ opacity: 0.76; }}
    }}
    @keyframes hearthC {{
      0%, 100% {{ opacity: 0.72; }}
      34% {{ opacity: 0.58; }}
      64% {{ opacity: 0.98; }}
      88% {{ opacity: 0.70; }}
    }}
    @keyframes brazierHaloFlicker {{
      0%, 100% {{ transform: scale(0.98); opacity: 0.86; }}
      11% {{ transform: scale(1.03); opacity: 0.97; }}
      19% {{ transform: scale(0.97); opacity: 0.81; }}
      33% {{ transform: scale(1.04); opacity: 1.00; }}
      47% {{ transform: scale(0.99); opacity: 0.88; }}
      58% {{ transform: scale(1.02); opacity: 0.95; }}
      74% {{ transform: scale(0.97); opacity: 0.83; }}
    }}
    @keyframes brazierPoolFlicker {{
      0%, 100% {{ transform: scale(0.97); opacity: 0.76; }}
      16% {{ transform: scale(1.02); opacity: 0.92; }}
      34% {{ transform: scale(0.96); opacity: 0.78; }}
      52% {{ transform: scale(1.04); opacity: 0.96; }}
      71% {{ transform: scale(0.98); opacity: 0.82; }}
    }}
    @keyframes brazierCoreFlicker {{
      0%, 100% {{ transform: scale(0.98); opacity: 0.88; }}
      13% {{ transform: scale(1.04); opacity: 1.00; }}
      27% {{ transform: scale(0.97); opacity: 0.84; }}
      41% {{ transform: scale(1.03); opacity: 0.98; }}
      59% {{ transform: scale(0.97); opacity: 0.86; }}
      77% {{ transform: scale(1.02); opacity: 0.96; }}
    }}
    .night-cloud-1 {{ animation: nightCloudFloat 137s linear infinite -31s; }}
    .night-cloud-2 {{ animation: nightCloudFloat 157s linear infinite -97s; }}
    .night-grass-a {{ transform-box: fill-box; transform-origin: center; animation: nightGrassA 19.7s ease-in-out infinite; }}
    .night-grass-b {{ transform-box: fill-box; transform-origin: center; animation: nightGrassB 23.9s ease-in-out infinite; }}
    .snow-sheen {{ animation: snowSheen 19.3s ease-in-out infinite; }}
    .star-twinkle-a {{ transform-box: fill-box; transform-origin: center; animation: starTwinkleA 5.4s ease-in-out infinite; }}
    .star-twinkle-b {{ transform-box: fill-box; transform-origin: center; animation: starTwinkleB 6.2s ease-in-out infinite; }}
    .mist-drift {{ animation: mistDrift 53s ease-in-out infinite; }}
    .night-smoke-a {{ transform-box: fill-box; transform-origin: center; animation: nightSmokeA 13.7s ease-out infinite; }}
    .night-smoke-b {{ transform-box: fill-box; transform-origin: center; animation: nightSmokeB 13.7s ease-out infinite; }}
    .night-river-a {{ animation: nightRiverFlowA 19.3s linear infinite; }}
    .night-river-b {{ animation: nightRiverFlowB 23.7s linear infinite; }}
    .ember-rise-a {{ transform-box: fill-box; transform-origin: center; animation: emberRiseA 4.7s ease-out infinite; }}
    .ember-rise-b {{ transform-box: fill-box; transform-origin: center; animation: emberRiseB 5.3s ease-out infinite; }}
    .hearth-a {{ animation: hearthA 6.3s ease-in-out infinite; }}
    .hearth-b {{ animation: hearthB 7.1s ease-in-out infinite; }}
    .hearth-c {{ animation: hearthC 5.9s ease-in-out infinite; }}
    .brazier-halo-flicker {{ transform-box: fill-box; transform-origin: center; animation: brazierHaloFlicker 2.1s linear infinite; }}
    .brazier-pool-flicker {{ transform-box: fill-box; transform-origin: center; animation: brazierPoolFlicker 2.1s linear infinite; }}
    .brazier-core-flicker {{ transform-box: fill-box; transform-origin: center; animation: brazierCoreFlicker 1.7s linear infinite; }}
{night_hero_css}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .night-cloud-1 {{ transform: translateX(140px); opacity: 0.70; }}
      .night-cloud-2 {{ transform: translateX(560px); opacity: 0.64; }}
      .night-grass-a, .night-grass-b {{ opacity: 0; }}
      .snow-sheen {{ opacity: 0.56; }}
      .hearth-a, .hearth-b, .hearth-c {{ opacity: 0.84; }}
      .brazier-halo-flicker, .brazier-pool-flicker, .brazier-core-flicker {{ opacity: 0.90; transform: none; }}
      .star-twinkle-a, .star-twinkle-b {{ opacity: 0.78; transform: none; }}
      .mist-drift {{ opacity: 0.62; }}
      .night-smoke-a, .night-smoke-b {{ opacity: 0.22; transform: translate(16px, -11px) scale(1.1); }}
      .night-river-a, .night-river-b {{ opacity: 0.26; }}
      .ember-rise-a, .ember-rise-b {{ opacity: 0; }}{night_reduced_hero}
    }}"""

        mode_fx = f"""
    <!-- 1b. Cool Midnight Terrain Glaze (applied right after base image and before all screen-blended warm glows) -->
    <rect x="0" y="0" width="1344" height="756" fill="url(#nightTerrainGlaze)" style="mix-blend-mode:multiply"/>

    <!-- 2. Moonlit Grass Wind-Waves across the Dark Plains -->
    {night_grass_xml}

    <!-- 3. Merged Screen-Blend Night Atmosphere, Stars, Clouds, Mist, River, Smoke, Firelight and Braziers -->
    <g id="night-screen-fx" style="mix-blend-mode:screen">
      <g id="night-sky-fx" mask="url(#mountainSkyMask)" opacity="{stars_op}">
        {stars_xml}{shooting_star_xml}
      </g>

      <g id="night-clouds" mask="url(#mountainSkyMask)" opacity="{night_cloud_op}">
        <g class="night-cloud-1">
          <g filter="url(#nightCloudFilter)">
            <ellipse cx="180" cy="108" rx="170" ry="34" fill="url(#nightCloudGrad)"/>
            <ellipse cx="260" cy="94" rx="120" ry="36" fill="url(#nightCloudGrad)"/>
          </g>
        </g>
        <g class="night-cloud-2">
          <g filter="url(#nightCloudFilter)">
            <ellipse cx="160" cy="178" rx="155" ry="26" fill="url(#nightCloudGrad)" opacity="0.90"/>
            <ellipse cx="235" cy="164" rx="108" ry="28" fill="url(#nightCloudGrad)" opacity="0.94"/>
          </g>
        </g>
      </g>

      {snow_sheen_xml}{beacons_dark_xml}

      {mist_xml}

      {night_river_xml}

      {night_smoke_xml}

      <g id="meduseld-firelight" opacity="{hearth_op}">
        {firelight_xml}
      </g>

      <g id="gate-braziers" opacity="{brazier_op}">
        {braziers_xml}
      </g>

      {embers_xml}
    </g>{night_hero_fx}"""
    else:
        sunbeams_xml = build_alpine_sunbeams(is_home)
        spindrift_xml = build_mountain_spindrift(is_home)
        roof_shimmer_xml = build_meduseld_roof_shimmer(is_home)
        river_shimmer_xml = build_valley_river_shimmer(is_home)
        meadow_motes_xml = build_meadow_motes(is_home)
        smoke_xml = build_chimney_smoke(is_home)
        grass_xml = build_grass_wind_waves(is_home)

        defs_mode = """    <filter id="alpineCloud" x="-25%" y="-35%" width="150%" height="170%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.011 0.022" numOctaves="2" seed="24" result="rawNoise"/>
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                3.0 0 0 0 -0.84" result="cloudAlpha"/>
      <feComposite in="SourceGraphic" in2="cloudAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="1.6"/>
    </filter>
    <filter id="sunbeamFeather" x="-15%" y="-15%" width="130%" height="130%">
      <feGaussianBlur stdDeviation="14"/>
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
    <!-- Feathered Golden Alpine Sunbeam Gradient -->
    <linearGradient id="sunbeamGrad" x1="15%" y1="0%" x2="82%" y2="100%">
      <stop offset="0%" stop-color="#fff5d0" stop-opacity="0.06"/>
      <stop offset="22%" stop-color="#fff0bc" stop-opacity="0.20"/>
      <stop offset="60%" stop-color="#ffe194" stop-opacity="0.10"/>
      <stop offset="86%" stop-color="#f5c968" stop-opacity="0.03"/>
      <stop offset="100%" stop-color="#e8b850" stop-opacity="0"/>
    </linearGradient>
    <!-- Meduseld Golden Roof Sunlit Shimmer -->
    <radialGradient id="roofShimmerGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff3b8" stop-opacity="0.46"/>
      <stop offset="52%" stop-color="#f2c862" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="#d49c34" stop-opacity="0"/>
    </radialGradient>
    <!-- Subtle Plains Cloud Shadow Gradient -->
    <radialGradient id="plainsShadowGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#383020" stop-opacity="0.11"/>
      <stop offset="58%" stop-color="#3c3424" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#3c3424" stop-opacity="0"/>
    </radialGradient>
    <!-- Golden Grass Wind-Wave Highlight -->
    <radialGradient id="grassWaveGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffefba" stop-opacity="0.50"/>
      <stop offset="55%" stop-color="#edd27a" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="#d4b458" stop-opacity="0"/>
    </radialGradient>
    <!-- Alpine Summit Snow Spindrift Gradient -->
    <radialGradient id="spindriftGrad" cx="22%" cy="50%" r="74%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.72"/>
      <stop offset="40%" stop-color="#f2f8ff" stop-opacity="0.38"/>
      <stop offset="78%" stop-color="#d8e6f5" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#c8dcf0" stop-opacity="0"/>
    </radialGradient>
    <!-- Meduseld & Village Chimney Smoke Gradient -->
    <radialGradient id="chimneySmokeGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f7f4ec" stop-opacity="0.78"/>
      <stop offset="52%" stop-color="#e2dcd0" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#cfc8bc" stop-opacity="0"/>
    </radialGradient>
    <!-- Painterly Desaturated Rohan Banner Cloth & Fold-Shading Gradients -->
    <linearGradient id="bannerClothGrad" x1="0%" y1="0%" x2="100%" y2="18%">
      <stop offset="0%" stop-color="#365433"/>
      <stop offset="32%" stop-color="#456940"/>
      <stop offset="62%" stop-color="#314c2e"/>
      <stop offset="86%" stop-color="#3f613b"/>
      <stop offset="100%" stop-color="#2c4429"/>
    </linearGradient>
    <linearGradient id="bannerGoldGrad" x1="0%" y1="0%" x2="100%" y2="12%">
      <stop offset="0%" stop-color="#bca25c"/>
      <stop offset="38%" stop-color="#d1b870"/>
      <stop offset="70%" stop-color="#a88f4c"/>
      <stop offset="100%" stop-color="#967d40"/>
    </linearGradient>
    <linearGradient id="bannerFoldShade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#e8e2c8" stop-opacity="0.22"/>
      <stop offset="48%" stop-color="#1b2619" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#141e13" stop-opacity="0.36"/>
    </linearGradient>"""

        calm_attr = "" if is_home else ' class="calm-hide"'
        banners_xml = build_rohan_banners()
        riders_xml = build_road_riders()
        hawks_xml = build_mountain_hawks()
        beacons_light_xml = build_gondor_beacons_light(calm_attr)
        day_hero_css = """    @keyframes bannerWave {
      0%, 100% { transform: skewY(-1.0deg) scaleX(1.01); }
      38% { transform: skewY(3.4deg) scaleX(0.96); }
      72% { transform: skewY(1.2deg) scaleX(1.00); }
    }
    @keyframes riderPathA {
      0% { transform: translate(925px, 616px) scale(0.94); opacity: 0; }
      8% { opacity: 0.86; }
      34% { transform: translate(1058px, 566px) scale(0.86); opacity: 0.90; }
      58% { transform: translate(1072px, 538px) scale(0.78); opacity: 0.86; }
      80% { transform: translate(998px, 502px) scale(0.70); opacity: 0.82; }
      94% { opacity: 0.68; }
      100% { transform: translate(1044px, 464px) scale(0.62); opacity: 0; }
    }
    @keyframes riderPathB {
      0% { transform: translate(1042px, 466px) scale(0.62); opacity: 0; }
      10% { opacity: 0.80; }
      32% { transform: translate(996px, 504px) scale(0.70); opacity: 0.84; }
      60% { transform: translate(1070px, 540px) scale(0.80); opacity: 0.88; }
      88% { opacity: 0.82; }
      100% { transform: translate(932px, 614px) scale(0.92); opacity: 0; }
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
      0%, 68%, 100% { transform: scaleY(1); }
      76% { transform: scaleY(0.45); }
      84% { transform: scaleY(0.96); }
      91% { transform: scaleY(0.68); }
    }
    .banner-wave { transform-box: fill-box; transform-origin: left center; animation: bannerWave 2.71s ease-in-out infinite; }
    .rider-path-a { animation: riderPathA 67s linear infinite; }
    .rider-path-b { animation: riderPathB 83s linear infinite; }
    .hawk-a { animation: hawkGlideA 43.3s ease-in-out infinite; }
    .hawk-b { animation: hawkGlideB 49.9s ease-in-out infinite; }
    .hawk-flap { transform-box: fill-box; transform-origin: center; animation: hawkFlap 7.3s ease-in-out infinite; }"""
        day_hero_fx = f"""
    <!-- 6. Painterly Fold-Shaded Rohan Banners -->
    <g id="rohan-banners"{calm_attr} opacity="0.92">
      {banners_xml}
    </g>

    <!-- 7. Distant Horse-Rider Silhouettes on the Winding Road -->
    <g id="road-riders"{calm_attr}>
      {riders_xml}
    </g>

    <!-- 8. High Soaring Mountain Hawks -->
    <g id="mountain-hawks"{calm_attr} opacity="0.78">
      {hawks_xml}
    </g>{beacons_light_xml}"""
        day_reduced_hero = """
      .banner-wave { transform: none; }
      .rider-path-a, .rider-path-b { opacity: 0; display: none; }
      .hawk-a, .hawk-b { opacity: 0; display: none; }"""

        style_mode = f"""    /* Day Alpine Clouds, Sunbeams, Roof and River Shimmer, Meadow Motes, Grass Waves and Smoke */
    @keyframes cloudFloat {{
      0% {{ transform: translateX(-320px); opacity: 0; }}
      10% {{ opacity: 0.90; }}
      88% {{ opacity: 0.90; }}
      100% {{ transform: translateX(1260px); opacity: 0; }}
    }}
    @keyframes sunbeamBreatheA {{
      0%, 100% {{ opacity: 0.42; }}
      46% {{ opacity: 0.92; }}
    }}
    @keyframes sunbeamBreatheB {{
      0%, 100% {{ opacity: 0.50; }}
      52% {{ opacity: 0.96; }}
    }}
    @keyframes roofShimmer {{
      0%, 100% {{ opacity: 0.34; transform: scale(0.95); }}
      50% {{ opacity: 0.96; transform: scale(1.06); }}
    }}
    @keyframes riverFlowA {{
      0% {{ stroke-dashoffset: 0; opacity: 0.22; }}
      48% {{ stroke-dashoffset: -25; opacity: 0.38; }}
      100% {{ stroke-dashoffset: -50; opacity: 0.22; }}
    }}
    @keyframes riverFlowB {{
      0% {{ stroke-dashoffset: 0; opacity: 0.28; }}
      52% {{ stroke-dashoffset: -22; opacity: 0.16; }}
      100% {{ stroke-dashoffset: -44; opacity: 0.28; }}
    }}
    @keyframes moteDriftA {{
      0% {{ transform: translate(-24px, 8px) scale(0.75); opacity: 0; }}
      18% {{ transform: translate(18px, -4px) scale(1.05); opacity: 0.92; }}
      54% {{ transform: translate(78px, 6px) scale(0.95); opacity: 0.80; }}
      84% {{ transform: translate(132px, -8px) scale(0.85); opacity: 0.46; }}
      100% {{ transform: translate(168px, -2px) scale(0.60); opacity: 0; }}
    }}
    @keyframes moteDriftB {{
      0% {{ transform: translate(-18px, -6px) scale(0.70); opacity: 0; }}
      20% {{ transform: translate(26px, 6px) scale(1.00); opacity: 0.86; }}
      58% {{ transform: translate(88px, -8px) scale(0.92); opacity: 0.74; }}
      86% {{ transform: translate(138px, 4px) scale(0.80); opacity: 0.40; }}
      100% {{ transform: translate(174px, -4px) scale(0.55); opacity: 0; }}
    }}
    @keyframes plainsShadowDrift {{
      0% {{ transform: translateX(-280px); opacity: 0; }}
      12% {{ opacity: 1; }}
      86% {{ opacity: 1; }}
      100% {{ transform: translateX(1260px); opacity: 0; }}
    }}
    @keyframes grassWaveA {{
      0% {{ transform: translateX(-115px) scaleX(0.92); opacity: 0; }}
      22% {{ opacity: 0.92; }}
      76% {{ opacity: 0.78; }}
      100% {{ transform: translateX(155px) scaleX(1.10); opacity: 0; }}
    }}
    @keyframes grassWaveB {{
      0% {{ transform: translateX(-100px) scaleX(0.94); opacity: 0; }}
      26% {{ opacity: 0.86; }}
      72% {{ opacity: 0.74; }}
      100% {{ transform: translateX(145px) scaleX(1.08); opacity: 0; }}
    }}
    @keyframes smokeRiseA {{
      0% {{ transform: translate(0px, 0px) scale(0.55); opacity: 0; }}
      16% {{ transform: translate(12px, -8px) scale(0.86); opacity: 0.76; }}
      48% {{ transform: translate(32px, -21px) scale(1.28); opacity: 0.52; }}
      78% {{ transform: translate(50px, -31px) scale(1.70); opacity: 0.24; }}
      100% {{ transform: translate(66px, -38px) scale(2.05); opacity: 0; }}
    }}
    @keyframes smokeRiseB {{
      0% {{ transform: translate(0px, 0px) scale(0.50); opacity: 0; }}
      18% {{ transform: translate(14px, -7px) scale(0.88); opacity: 0.72; }}
      52% {{ transform: translate(35px, -19px) scale(1.32); opacity: 0.48; }}
      80% {{ transform: translate(54px, -29px) scale(1.75); opacity: 0.22; }}
      100% {{ transform: translate(70px, -36px) scale(2.10); opacity: 0; }}
    }}
    .cloud-1 {{ animation: cloudFloat 149s linear infinite -37s; }}
    .cloud-2 {{ animation: cloudFloat 157s linear infinite -103s; }}
    .sunbeam-a {{ animation: sunbeamBreatheA 23s ease-in-out infinite; }}
    .sunbeam-b {{ animation: sunbeamBreatheB 31s ease-in-out infinite; }}
    .roof-shimmer {{ transform-box: fill-box; transform-origin: center; animation: roofShimmer 15.7s ease-in-out infinite; }}
    .river-flow-a {{ animation: riverFlowA 19.3s linear infinite; }}
    .river-flow-b {{ animation: riverFlowB 23.7s linear infinite; }}
    .mote-drift-a {{ transform-box: fill-box; transform-origin: center; animation: moteDriftA 14.3s ease-in-out infinite; }}
    .mote-drift-b {{ transform-box: fill-box; transform-origin: center; animation: moteDriftB 17.3s ease-in-out infinite; }}
    .cloud-shadow-1 {{ animation: plainsShadowDrift 79s linear infinite -23s; }}
    .cloud-shadow-2 {{ animation: plainsShadowDrift 113s linear infinite -67s; }}
    .grass-wave-a {{ transform-box: fill-box; transform-origin: center; animation: grassWaveA 19.3s ease-in-out infinite; }}
    .grass-wave-b {{ transform-box: fill-box; transform-origin: center; animation: grassWaveB 23.7s ease-in-out infinite; }}
    @keyframes spindriftBlowA {{
      0% {{ transform: translate(0px, 2px) scaleX(0.55) scaleY(0.72); opacity: 0; }}
      18% {{ transform: translate(34px, -4px) scaleX(1.02) scaleY(0.98); opacity: 0.90; }}
      58% {{ transform: translate(102px, -14px) scaleX(1.52) scaleY(1.22); opacity: 0.52; }}
      100% {{ transform: translate(168px, -23px) scaleX(1.92) scaleY(1.40); opacity: 0; }}
    }}
    @keyframes spindriftBlowB {{
      0% {{ transform: translate(0px, 1px) scaleX(0.50) scaleY(0.68); opacity: 0; }}
      20% {{ transform: translate(40px, -5px) scaleX(1.08) scaleY(1.00); opacity: 0.86; }}
      62% {{ transform: translate(116px, -16px) scaleX(1.60) scaleY(1.26); opacity: 0.48; }}
      100% {{ transform: translate(188px, -26px) scaleX(2.00) scaleY(1.44); opacity: 0; }}
    }}
    .spindrift-a {{ transform-box: fill-box; transform-origin: left center; animation: spindriftBlowA 7.9s ease-out infinite; }}
    .spindrift-b {{ transform-box: fill-box; transform-origin: left center; animation: spindriftBlowB 9.7s ease-out infinite; }}
    .smoke-rise-a {{ transform-box: fill-box; transform-origin: center; animation: smokeRiseA 13.7s ease-out infinite; }}
    .smoke-rise-b {{ transform-box: fill-box; transform-origin: center; animation: smokeRiseB 13.7s ease-out infinite; }}
{day_hero_css}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .cloud-1 {{ transform: translateX(150px); opacity: 0.80; }}
      .cloud-2 {{ transform: translateX(520px); opacity: 0.72; }}
      .sunbeam-a, .sunbeam-b {{ opacity: 0.56; }}
      .roof-shimmer {{ opacity: 0.52; transform: none; }}
      .river-flow-a, .river-flow-b {{ opacity: 0.28; }}
      .mote-drift-a, .mote-drift-b {{ opacity: 0; }}
      .cloud-shadow-1 {{ transform: translateX(180px); opacity: 0.70; }}
      .cloud-shadow-2 {{ transform: translateX(620px); opacity: 0.62; }}
      .grass-wave-a, .grass-wave-b {{ opacity: 0; }}
      .smoke-rise-a, .smoke-rise-b {{ opacity: 0.24; transform: translate(8px, -18px) scale(1.1); }}
      .spindrift-a, .spindrift-b {{ opacity: 0.32; transform: translate(34px, -5px) scaleX(1.1); }}{day_reduced_hero}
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

    <!-- 4. Merged Screen-Blend Day Highlights (Sunbeams, Spindrift, Roof Shimmer, River Glints & Meadow Motes) -->
    <g id="day-screen-fx" style="mix-blend-mode:screen">
      {sunbeams_xml}

      {spindrift_xml}

      {roof_shimmer_xml}

      {river_shimmer_xml}

      {meadow_motes_xml}
    </g>

    <!-- 5. Soft S-Curve Chimney Smoke Rising from Meduseld & Cottages -->
    {smoke_xml}{day_hero_fx}"""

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
