#!/usr/bin/env python3
"""
Generate self-hosted, light/dark 3D isometric stepping-stone contribution basin
SVGs with a subtle brass Pac-Man path for github.com/tofyfathy12.

Zero third-party dependencies (Python stdlib only). Zero secrets required.
Reads the public GitHub contributions calendar HTML for USERNAME.
"""

from __future__ import annotations

import datetime as dt
import html
import math
import pathlib
import re
import sys
import urllib.request
from typing import Dict, List, Tuple

USERNAME = "tofyfathy12"
CONTRIB_URL = f"https://github.com/users/{USERNAME}/contributions"
OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "assets"

THEMES = {
    "dark": {
        "canvas": "#0D1117",
        "basin_rim_top": "#2A3E63",
        "basin_rim_left": "#1D2E52",
        "basin_rim_right": "#362E42",
        "water_base": "#15284A",
        "water_stroke": "#335178",
        "levels": [
            ("#172A4D", "#12213D", "#0E1A30"),  # 0: cobalt-teal calm water tile
            ("#2E4E78", "#233C5E", "#1A2C46"),  # 1: City rain slate stone
            ("#4D6F94", "#3B5776", "#2B4058"),  # 2: steel-teal rising stone
            ("#C89445", "#A27636", "#7D5927"),  # 3: warm honey sandstone
            ("#F0B85A", "#CC9844", "#99702E"),  # 4: lit honey-amber peak
        ],
        "pacman": "#F0B85A",
        "pacman_stroke": "#0D1117",
        "dot": "#F0B85A",
        "dot_dim": "#335178",
        "text": "#EDF2F7",
        "muted": "#8FAAC2",
        "label_bg": "#0D1117",
        "legend_border": "#38567D",
        "filigree": "#4D6F94",
        "mote": "#F0B85A",
    },
    "light": {
        "canvas": "#F5F1E8",
        "basin_rim_top": "#DCD3C2",
        "basin_rim_left": "#C8BEB8",
        "basin_rim_right": "#B5A8AE",
        "water_base": "#D7E6EE",
        "water_stroke": "#9FB9C9",
        "levels": [
            ("#D2E2EC", "#C2D6E2", "#B2C9D6"),  # 0: luminous sea-glass water tile
            ("#8DB0C7", "#7498B0", "#5C7E96"),  # 1: sunlit harbor limestone
            ("#557C9E", "#426482", "#314C66"),  # 2: cobalt-teal slate stone
            ("#C4882E", "#A16E23", "#7D5419"),  # 3: warm antique amber
            ("#9E5B2A", "#82481F", "#653616"),  # 4: antique bronze-ochre peak
        ],
        "pacman": "#9E5B2A",
        "pacman_stroke": "#F5F1E8",
        "dot": "#C4882E",
        "dot_dim": "#A9C0CF",
        "text": "#172338",
        "muted": "#4F6B85",
        "label_bg": "#F5F1E8",
        "legend_border": "#C5BAAB",
        "filigree": "#8D7F7A",
        "mote": "#C4882E",
    },
}

HEIGHTS = [0, 5, 10, 16, 23]


def fetch_contributions(username: str) -> Tuple[List[Tuple[dt.date, int, int]], int]:
    """Fetch (date, level, count) entries and total count from GitHub's public fragment."""
    req = urllib.request.Request(
        CONTRIB_URL,
        headers={
            "User-Agent": "tofyfathy12-profile-activity/1.0",
            "Accept": "text/html",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = resp.read().decode("utf-8", errors="replace")

    total = 0
    m_total = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", body)
    if m_total:
        total = int(m_total.group(1).replace(",", ""))

    # Extract tooltip counts by cell id (e.g., contribution-day-component-0-12)
    counts_by_id: Dict[str, int] = {}
    for tid, text in re.findall(
        r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', body
    ):
        clean = html.unescape(text).strip()
        if clean.lower().startswith("no contributions"):
            counts_by_id[tid] = 0
        else:
            mc = re.match(r"([\d,]+)\s+contribution", clean)
            if mc:
                counts_by_id[tid] = int(mc.group(1).replace(",", ""))

    entries: List[Tuple[dt.date, int, int]] = []
    for tag in re.findall(r"<td\b[^>]*class=\"ContributionCalendar-day\"[^>]*>", body):
        md = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        ml = re.search(r'data-level="([0-4])"', tag)
        mi = re.search(r'id="([^"]+)"', tag)
        if not md or not ml:
            continue
        date = dt.date.fromisoformat(md.group(1))
        level = int(ml.group(1))
        cnt = counts_by_id.get(mi.group(1), 0) if mi else 0
        entries.append((date, level, cnt))

    if not entries:
        raise RuntimeError("No contribution cells parsed from GitHub response.")

    entries.sort(key=lambda x: x[0])
    if total == 0:
        total = sum(c for _, _, c in entries)
    return entries, total


def build_grid(entries: List[Tuple[dt.date, int, int]]) -> Tuple[List[List[Tuple[dt.date, int, int]]], int]:
    """Organize entries into columns (weeks) × 7 rows (Sun=0..Sat=6)."""
    # GitHub weekday: Sun=0, Mon=1, ..., Sat=6
    def gh_dow(d: dt.date) -> int:
        return (d.weekday() + 1) % 7

    first_date = entries[0][0]
    start_pad = gh_dow(first_date)
    by_date = {d: (d, lvl, cnt) for d, lvl, cnt in entries}
    last_date = entries[-1][0]
    start_date = first_date - dt.timedelta(days=start_pad)

    total_days = (last_date - start_date).days + 1
    num_weeks = math.ceil(total_days / 7)
    grid: List[List[Tuple[dt.date, int, int]]] = []
    for w in range(num_weeks):
        col = []
        for r in range(7):
            cur = start_date + dt.timedelta(days=w * 7 + r)
            col.append(by_date.get(cur, (cur, 0, 0)))
        grid.append(col)
    return grid, num_weeks


def poly(pts: List[Tuple[float, float]]) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def render_svg(
    entries: List[Tuple[dt.date, int, int]],
    total: int,
    theme_name: str,
) -> str:
    t = THEMES[theme_name]
    grid, num_weeks = build_grid(entries)

    # Compact sleek isometric basin with generous margins so ZERO corners clip!
    width = 960
    height = 316

    def proj(gx: float, gy: float) -> Tuple[float, float]:
        # Horizontal-forward oblique-isometric basis: wide readable river of 53 weeks
        ox = 90.0
        oy = 112.0
        ux, uy = 13.0, -1.25   # +1 week travels right and slightly up
        vx, vy = -6.8, 10.6    # +1 day (Sun->Sat) travels down-left
        return ox + gx * ux + gy * vx, oy + gx * uy + gy * vy

    # Corners of outer carved stone rim (padded slightly around the 0..num_weeks x 0..7 grid)
    pad = 0.55
    rim_thick = 13.0
    c_nw = proj(-pad, -pad)
    c_ne = proj(num_weeks - 1 + pad + 1.0, -pad)
    c_se = proj(num_weeks - 1 + pad + 1.0, 6 + pad + 1.0)
    c_sw = proj(-pad, 6 + pad + 1.0)

    # Inner water lip
    ip = 0.12
    i_nw = proj(-ip, -ip)
    i_ne = proj(num_weeks - 1 + ip + 1.0, -ip)
    i_se = proj(num_weeks - 1 + ip + 1.0, 6 + ip + 1.0)
    i_sw = proj(-ip, 6 + ip + 1.0)

    # Center the entire basin + shadow cleanly between y=76 and y=262
    all_rim = [c_nw, c_ne, c_se, c_sw]
    min_x = min(p[0] for p in all_rim)
    max_x = max(p[0] for p in all_rim)
    min_y = min(p[1] for p in all_rim)
    max_y = max(p[1] for p in all_rim) + rim_thick
    shift_x = (width - (max_x - min_x)) / 2.0 - min_x
    basin_h = max_y - min_y
    shift_y = 84.0 + max(0.0, (180.0 - basin_h) / 2.0) - min_y

    def P(gx: float, gy: float, z: float = 0.0) -> Tuple[float, float]:
        x, y = proj(gx, gy)
        return x + shift_x, y + shift_y - z

    def shift_pt(pt: Tuple[float, float], z: float = 0.0) -> Tuple[float, float]:
        return pt[0] + shift_x, pt[1] + shift_y - z

    cnw, cne, cse, csw = map(shift_pt, (c_nw, c_ne, c_se, c_sw))
    inw, ine, ise, isw = map(shift_pt, (i_nw, i_ne, i_se, i_sw))

    parts: List[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" '
        f'role="img" aria-label="3D isometric contribution basin for {USERNAME}: {total} contributions in the last year">'
    )

    parts.append(
        f"""  <style>
    .title {{
      font-family: Georgia, Cambria, "Times New Roman", serif;
      font-size: 22px;
      fill: {t["text"]};
      letter-spacing: 0.01em;
    }}
    .meta {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      font-size: 14.5px;
      fill: {t["muted"]};
      letter-spacing: 0.01em;
    }}
    .month {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      font-size: 13px;
      fill: {t["muted"]};
      letter-spacing: 0.02em;
    }}
  </style>"""
    )

    # Background rounded plate
    parts.append(f'  <rect x="0" y="0" width="{width}" height="{height}" rx="12" fill="{t["canvas"]}"/>')

    # Header row + Hallownest diamond end-caps
    parts.append(f'  <text x="36" y="38" class="title">Activity</text>')
    parts.append(
        f'  <text x="{width - 36}" y="38" text-anchor="end" class="meta">'
        f'{total:,} contributions · past 12 months</text>'
    )
    parts.append(
        f'  <line x1="42" y1="50" x2="{width - 42}" y2="50" stroke="{t["water_stroke"]}" stroke-width="1"/>'
    )
    for dx in (36, width - 36):
        parts.append(
            f'  <polygon points="{dx},46.5 {dx + 3.5},50 {dx},53.5 {dx - 3.5},50" '
            f'fill="none" stroke="{t["filigree"]}" stroke-width="1" opacity="0.85"/>'
        )

    # Subtle static Lumafly pinpoints in safe open margins (clear of text, months, and basin)
    for mx, my, mr in ((62, 92, 1.3), (88, 118, 1.1), (896, 152, 1.4), (868, 224, 1.2), (116, 76, 1.2)):
        parts.append(f'  <circle cx="{mx}" cy="{my}" r="4.0" fill="{t["mote"]}" opacity="0.14"/>')
        parts.append(f'  <circle cx="{mx}" cy="{my}" r="{mr}" fill="{t["mote"]}" opacity="0.62"/>')

    # Outer soft shadow under basin
    shadow_pts = [
        (cnw[0], cnw[1] + rim_thick + 8),
        (cne[0], cne[1] + rim_thick + 8),
        (cse[0], cse[1] + rim_thick + 10),
        (csw[0], csw[1] + rim_thick + 10),
    ]
    parts.append(f'  <polygon points="{poly(shadow_pts)}" fill="#000000" opacity="{"0.28" if theme_name == "dark" else "0.08"}"/>')

    # Carved outer stone basin walls (front-facing SW->SE and SE->NE)
    front_wall = [csw, cse, (cse[0], cse[1] + rim_thick), (csw[0], csw[1] + rim_thick)]
    right_wall = [cse, cne, (cne[0], cne[1] + rim_thick), (cse[0], cse[1] + rim_thick)]
    parts.append(f'  <polygon points="{poly(front_wall)}" fill="{t["basin_rim_left"]}"/>')
    parts.append(f'  <polygon points="{poly(right_wall)}" fill="{t["basin_rim_right"]}"/>')
    # Subtle carved masonry seam ticks along the front stone wall (~70px spacing)
    wall_len = math.hypot(cse[0] - csw[0], cse[1] - csw[1])
    num_seams = max(1, int(wall_len // 70))
    for k in range(1, num_seams):
        f = k / num_seams
        sx = csw[0] + (cse[0] - csw[0]) * f
        sy = csw[1] + (cse[1] - csw[1]) * f
        parts.append(
            f'  <line x1="{sx:.1f}" y1="{sy + 0.5:.1f}" x2="{sx:.1f}" y2="{sy + rim_thick - 0.5:.1f}" '
            f'stroke="{t["filigree"]}" stroke-width="0.9" opacity="0.32"/>'
        )

    # Basin top stone deck with recessed water polygon
    parts.append(f'  <polygon points="{poly([cnw, cne, cse, csw])}" fill="{t["basin_rim_top"]}" stroke="{t["water_stroke"]}" stroke-width="0.9"/>')
    parts.append(f'  <polygon points="{poly([inw, ine, ise, isw])}" fill="{t["water_base"]}" stroke="{t["water_stroke"]}" stroke-width="1"/>')

    # Recessed inner basin lip shading (top-left inner wall depth)
    inner_lip_back = [inw, ine, (ine[0], ine[1] + 4.5), (inw[0], inw[1] + 4.5)]
    inner_lip_left = [inw, isw, (isw[0], isw[1] + 4.5), (inw[0], inw[1] + 4.5)]
    lip_color = "#0C1220" if theme_name == "dark" else "#BFCFD9"
    parts.append(f'  <polygon points="{poly(inner_lip_back)}" fill="{lip_color}" opacity="0.55"/>')
    parts.append(f'  <polygon points="{poly(inner_lip_left)}" fill="{lip_color}" opacity="0.38"/>')

    # Month labels neatly along the far back edge of the basin
    seen_months = set()
    for w in range(num_weeks):
        d0 = grid[w][0][0]
        key = (d0.year, d0.month)
        if d0.day <= 7 and key not in seen_months and 1 <= w <= num_weeks - 2:
            seen_months.add(key)
            mx, my = P(w + 0.5, -0.95)
            parts.append(f'  <text x="{mx:.1f}" y="{my:.1f}" text-anchor="middle" class="month">{d0.strftime("%b")}</text>')

    # Exact painter's algorithm for ux>0, uy<0, vx<0, vy>0:
    # Outer loop: r ascending (back row -> front row, since vy = +10.6 dominates depth)
    # Inner loop: w descending (right -> left, since uy = -1.25 puts larger w slightly behind)
    # Guarantees tall blocks NEVER get clipped by neighbor tiles!
    gap = 0.13
    blocks: List[str] = []
    cell_tops: Dict[Tuple[int, int], Tuple[float, float, int]] = {}
    for r in range(7):
        for w in range(num_weeks - 1, -1, -1):
            _, lvl, _ = grid[w][r]
            h = HEIGHTS[lvl]
            top_col, left_col, right_col = t["levels"][lvl]

            x0, x1 = w + gap, w + 1 - gap
            y0, y1 = r + gap, r + 1 - gap
            p_nw = P(x0, y0, h)
            p_ne = P(x1, y0, h)
            p_se = P(x1, y1, h)
            p_sw = P(x0, y1, h)
            cx = (p_nw[0] + p_se[0]) / 2.0
            cy = (p_nw[1] + p_se[1]) / 2.0
            cell_tops[(w, r)] = (cx, cy, lvl)

            if lvl == 0:
                blocks.append(
                    f'  <polygon points="{poly([p_nw, p_ne, p_se, p_sw])}" '
                    f'fill="{top_col}" stroke="{t["water_stroke"]}" stroke-width="0.45" opacity="0.88"/>'
                )
            else:
                b_ne = P(x1, y0, 0)
                b_se = P(x1, y1, 0)
                b_sw = P(x0, y1, 0)
                # Right/east face & front/south face
                blocks.append(
                    f'  <polygon points="{poly([p_sw, p_se, b_se, b_sw])}" fill="{left_col}"/>'
                )
                blocks.append(
                    f'  <polygon points="{poly([p_se, p_ne, b_ne, b_se])}" fill="{right_col}"/>'
                )
                # Subtle top highlight stroke for crafted bevel
                hi = "#FFE2A3" if (theme_name == "dark" and lvl == 4) else ("#FFFFFF" if theme_name == "light" else "#ABC2C5")
                blocks.append(
                    f'  <polygon points="{poly([p_nw, p_ne, p_se, p_sw])}" '
                    f'fill="{top_col}" stroke="{hi}" stroke-width="0.4" stroke-opacity="0.28"/>'
                )

    parts.extend(blocks)

    # ---- Subtle Brass Pac-Man Path across the stepping-stone basin ----
    # Pick a clean, gentle meandering path (left→right across middle row 3, dipping gently
    # to row 2 or 4 wherever real contribution clusters exist so Pac-Man climbs real stones!)
    path_cells: List[Tuple[int, int]] = []
    cur_r = 3
    for w in range(num_weeks):
        # Find active row closest to row 3 in this week (preferring gentle continuity)
        active = [r for r in range(7) if grid[w][r][1] > 0]
        if active:
            target_r = min(active, key=lambda r: (abs(r - cur_r), abs(r - 3)))
            # Keep vertical jumps modest so the path feels graceful, not erratic
            if target_r > cur_r:
                for step_r in range(cur_r, target_r):
                    path_cells.append((w, step_r))
            elif target_r < cur_r:
                for step_r in range(cur_r, target_r, -1):
                    path_cells.append((w, step_r))
            cur_r = target_r
        path_cells.append((w, cur_r))

    # Deduplicate consecutive identical points and sample smooth polyline
    path_pts = [cell_tops[c][:2] for c in path_cells]
    # True cumulative Euclidean arc-length so static anchor (ax, ay) and dot timings
    # match SMIL animateMotion's arc-length phase `start_phase` to < 1px!
    cum_len: List[float] = [0.0]
    for i in range(1, len(path_pts)):
        seg = math.hypot(
            path_pts[i][0] - path_pts[i - 1][0],
            path_pts[i][1] - path_pts[i - 1][1],
        )
        cum_len.append(cum_len[-1] + seg)
    total_len = cum_len[-1] if cum_len[-1] > 0 else 1.0

    # Absolute route path for faint carved lantern channel line
    d_cmds = [f"M {path_pts[0][0]:.1f} {path_pts[0][1] - 3.5:.1f}"]
    for px, py in path_pts[1:]:
        d_cmds.append(f"L {px:.1f} {py - 3.5:.1f}")
    pac_path_d = " ".join(d_cmds)

    parts.append(
        f'  <path id="pac-route" d="{pac_path_d}" fill="none" stroke="{t["dot"]}" '
        f'stroke-width="1.15" stroke-opacity="0.22" stroke-linejoin="round" stroke-linecap="round"/>'
    )

    # Interpolate exact point (ax, ay) at arc-length fraction start_phase = 0.35
    dur_s = 30.0
    start_phase = 0.35
    target_len = start_phase * total_len
    ax, ay = path_pts[0][0], path_pts[0][1] - 3.5
    for i in range(1, len(path_pts)):
        if cum_len[i] >= target_len:
            seg = max(cum_len[i] - cum_len[i - 1], 1e-6)
            u = (target_len - cum_len[i - 1]) / seg
            ax = path_pts[i - 1][0] + (path_pts[i][0] - path_pts[i - 1][0]) * u
            ay = (path_pts[i - 1][1] + (path_pts[i][1] - path_pts[i - 1][1]) * u) - 3.5
            break

    # Relative path shifted by (-ax, -ay) so static non-SMIL fallback renders directly on-board
    rel_cmds = [f"M {path_pts[0][0] - ax:.1f} {path_pts[0][1] - 3.5 - ay:.1f}"]
    for px, py in path_pts[1:]:
        rel_cmds.append(f"L {px - ax:.1f} {py - 3.5 - ay:.1f}")
    pac_rel_path_d = " ".join(rel_cmds)

    # Small glowing lantern-dots placed sparsely along the route (every 3rd cell),
    # synced via exact cumulative arc-length fraction `frac`.
    n_pts = len(path_pts)
    dot_indices = list(range(0, n_pts, 3))
    for i in dot_indices:
        px, py = path_pts[i]
        frac = cum_len[i] / total_len
        t_eat = (frac - start_phase) % 1.0
        if frac >= start_phase:
            op0 = "0.92"
            e0 = max(0.01, min(0.95, t_eat - 0.015))
            e1 = min(0.97, e0 + 0.015)
            vals = "0.92;0.92;0.14;0.14;0.92"
            keys = f"0;{e0:.3f};{e1:.3f};0.985;1"
        else:
            op0 = "0.14"
            reset_t = max(0.02, 1.0 - start_phase - 0.02)
            eat_t = max(reset_t + 0.02, min(0.97, t_eat))
            vals = "0.14;0.14;0.92;0.92;0.14;0.14"
            keys = f"0;{reset_t:.3f};{min(0.96, reset_t + 0.015):.3f};{max(reset_t + 0.02, eat_t - 0.01):.3f};{eat_t:.3f};1"
        parts.append(
            f'  <circle cx="{px:.1f}" cy="{py - 4.0:.1f}" r="2.2" fill="{t["dot"]}" opacity="{op0}">'
            f'<animate attributeName="opacity" values="{vals}" keyTimes="{keys}" '
            f'dur="{dur_s:.0f}s" repeatCount="indefinite"/></circle>'
        )

    # Sleek minimal antique bronze/brass Pac-Man anchored at true 35% arc-length (never clips at 0,0!)
    parts.append(
        f"""  <g transform="translate({ax:.1f}, {ay:.1f})">
    <g class="pac-actor">
      <path fill="{t["pacman"]}" stroke="{t["pacman_stroke"]}" stroke-width="1.2"
        d="M 0,0 L 6.0,-4.4 A 7.4,7.4 0 1,0 6.0,4.4 Z">
        <animate attributeName="d"
          values="M 0,0 L 5.8,-4.6 A 7.4,7.4 0 1,0 5.8,4.6 Z;M 0,0 L 7.3,-0.7 A 7.4,7.4 0 1,0 7.3,0.7 Z;M 0,0 L 5.8,-4.6 A 7.4,7.4 0 1,0 5.8,4.6 Z"
          dur="0.48s" repeatCount="indefinite"/>
      </path>
      <animateMotion dur="{dur_s:.0f}s" repeatCount="indefinite" rotate="auto" begin="-10.5s" path="{pac_rel_path_d}"/>
    </g>
  </g>"""
    )

    # Legend & footer colophon inside the card (clean spacing below basin)
    leg_y = height - 20
    parts.append(
        f'  <text x="36" y="{leg_y}" class="meta">Updated weekly · carved stepping stones = active days</text>'
    )
    lx = width - 36 - 5 * 14 - 48
    parts.append(f'  <text x="{lx - 10}" y="{leg_y}" text-anchor="end" class="meta">Less</text>')
    for i in range(5):
        sw = t["levels"][i][0]
        parts.append(
            f'  <rect x="{lx + i * 14}" y="{leg_y - 10}" width="11" height="11" rx="2" '
            f'fill="{sw}" stroke="{t["legend_border"]}" stroke-width="0.6"/>'
        )
    parts.append(f'  <text x="{width - 36}" y="{leg_y}" text-anchor="end" class="meta">More</text>')

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    try:
        entries, total = fetch_contributions(USERNAME)
    except Exception as exc:
        print(f"ERROR fetching contributions for {USERNAME}: {exc}", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        svg = render_svg(entries, total, theme)
        out = OUT_DIR / f"activity-{theme}.svg"
        out.write_text(svg, encoding="utf-8")
        print(f"Wrote {out} ({len(svg.encode('utf-8'))} bytes, total={total})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
