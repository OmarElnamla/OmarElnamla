#!/usr/bin/env python3
"""Fire dragon: a pixel-art dragon flies over a GitHub contribution grid,
hovers above each column that has contributions, breathes fire down onto those
squares, leaves them burning and smoking, and grows bigger with every burn.

Usage: python fire_dragon.py <github-user> <output.svg>
Uses GITHUB_TOKEN (GraphQL) when set, otherwise reads the public calendar page.
Standard library only.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

# ---- look -------------------------------------------------------------------
CELL, GAP, PAD = 11, 3, 4                 # square size, gap, padding (px)
SKY = 58                                  # open sky above the grid (px)
LEVEL_COLORS = ["#1f2124", "#3a2a1a", "#6b4a22", "#a06a28", "#c8862a"]
EMBER = "#2b1810"
FIRE = ["#fff4b0", "#ffc23a", "#ff7a1f", "#d2361a", "#7a1f0a"]
PIX = 2                                   # size of one dragon pixel
SCALE_START, SCALE_END = 0.75, 1.6        # dragon grows from this to this
MAX_SECONDS = 40

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

# Dragon sprite, facing right. Mouth is at column 28, row 5 (the origin).
# B body, D dark scales, Y belly, E eye, H horn, T teeth, W wing, L wing bone
PALETTE = {"B": "#c8862a", "D": "#6b3a12", "Y": "#f2c26b", "E": "#fff3b0",
           "H": "#e8d9b5", "T": "#fff6e0", "W": "#9a3f16", "L": "#f2b552",
           "K": "#1a0a04"}
BODY = [
    "..........................H.",
    ".........................HH.",
    ".....................BBBBB..",
    "....................BBBEKBB.",
    "...................BBBBBBBBB",
    "..................BBBBBDTDTD",
    ".........BBBBBBBBBBBYYBBBB..",
    "...BBBBBBDBDBDBBBBBYYYYB....",
    ".BBB..BBBBBBBBBBBBYYYYB.....",
    "B......BBYYYYYYYYYYYBB......",
    "........BBBBBBBBBBBBB.......",
    ".........BB....BB...........",
    ".........BB....BB...........",
    "........DDD...DDD...........",
]
WING_UP = [  # drawn with its bottom-left at column 7, row 6
    "....W.......",
    "...WWW......",
    "..WWWWW.....",
    ".WWWWWWW....",
    "WWWWWWWWW...",
    ".WWLWWLWWW..",
    "..WWLWWLWWW.",
    "...WWWLWWWWW",
    "....WWWWWWWW",
    ".....WWWWWWW",
]
WING_DOWN = [  # near-side wing on the down stroke, top-left at column 8, row 7
    "LLLLLLLLLL",
    ".WWLWWLWWW",
    "..WWLWWLWW",
    "...WWLWWW.",
    "....WWLW..",
    ".....WW...",
    "......W...",
]
MOUTH = (28, 5)


# ---- data -------------------------------------------------------------------
def fetch_graphql(user, token):
    query = """query($u:String!){user(login:$u){contributionsCollection{
      contributionCalendar{weeks{contributionDays{date contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "fire-dragon"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], LEVELS.get(d["contributionLevel"], 0))
            for w in weeks for d in w["contributionDays"]]


def fetch_public_page(user):
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "fire-dragon"})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "replace")
    days = []
    for tag in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", html):
        date = re.search(r'data-date="([\d-]+)"', tag)
        level = re.search(r'data-level="(\d)"', tag)
        if date and level:
            days.append((date.group(1), int(level.group(1))))
    return days


def load_days(user):
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        try:
            return fetch_graphql(user, token)
        except Exception as e:  # fall back to the public page
            print(f"GraphQL failed ({e}); using public page", file=sys.stderr)
    return fetch_public_page(user)


def to_grid(days):
    """Return {(col,row): level} with col = week index, row = weekday (Sun=0)."""
    parsed = sorted((dt.date.fromisoformat(d), lvl) for d, lvl in days)
    first = parsed[0][0]
    first_sunday = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    grid = {}
    for day, lvl in parsed:
        col = (day - first_sunday).days // 7
        row = (day.weekday() + 1) % 7
        grid[(col, row)] = lvl
    return grid


# ---- drawing helpers --------------------------------------------------------
def px(cell):
    return PAD + cell * (CELL + GAP)


def sprite(rows, col0, row0):
    """Pixel map -> SVG rects, in dragon-local coordinates (mouth at 0,0)."""
    out = []
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch in PALETTE:
                x = (col0 + c - MOUTH[0]) * PIX
                y = (row0 + r - MOUTH[1]) * PIX
                out.append(f'<rect x="{x}" y="{y}" width="{PIX}" height="{PIX}" fill="{PALETTE[ch]}"/>')
    return "".join(out)


def times(ts, total):
    return ";".join(f"{min(max(t / total, 0), 1):.5f}" for t in ts)


# ---- choreography ------------------------------------------------------------
def choreograph(grid):
    cols = max(c for c, _ in grid) + 1
    width = px(cols) + PAD - GAP
    columns = {}
    for (c, r), lvl in grid.items():
        if lvl > 0:
            columns.setdefault(c, []).append(r)
    stops = sorted(columns)
    total_targets = sum(len(v) for v in columns.values())

    # pacing: keep the whole show under MAX_SECONDS
    breath = 0.6
    speed = 260.0                              # px per second
    est = 2.5 + len(stops) * breath + width / speed
    if est > MAX_SECONDS:
        k = MAX_SECONDS / est
        breath *= k
        speed /= k

    keys = []                                  # (time, x, y, scale)
    burns = []                                 # (time, col, rows)
    t, x, y = 0.0, -70.0, SKY * 0.35
    scale = SCALE_START
    keys.append((t, x, y, scale))
    eaten = 0
    for i, c in enumerate(stops):
        hx = px(c) + CELL / 2 - 16
        hy = SKY - 16 - (i % 2) * 6            # gentle up/down rhythm
        dist = ((hx - x) ** 2 + (hy - y) ** 2) ** 0.5
        t += max(0.25, dist / speed)
        x, y = hx, hy
        keys.append((t, x, y, scale))          # arrive
        burns.append((t + 0.08, c, sorted(columns[c])))
        eaten += len(columns[c])
        t += breath
        scale = SCALE_START + (SCALE_END - SCALE_START) * eaten / max(total_targets, 1)
        keys.append((t, x, y, scale))          # leave, a little bigger
    # victory climb and exit
    t += 1.2
    keys.append((t, width + 90, -10, scale))
    t += 1.8
    keys.append((t, width + 90, -10, scale))
    return keys, burns, breath, t, width


# ---- svg ---------------------------------------------------------------------
def build_svg(grid):
    keys, burns, breath, total, width = choreograph(grid)
    height = SKY + px(7) + PAD - GAP
    dur = f'dur="{total:.2f}s" repeatCount="indefinite"'
    kt = times([k[0] for k in keys], total)
    ease = ";".join(["0.45 0 0.55 1"] * (len(keys) - 1))

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
           f'width="{width}" height="{height}">',
           '<defs><radialGradient id="glow"><stop offset="0" stop-color="#ffb020" stop-opacity="0.55"/>'
           '<stop offset="1" stop-color="#ffb020" stop-opacity="0"/></radialGradient></defs>']

    burn_at = {}
    for bt, c, rows in burns:
        for r in rows:
            burn_at[(c, r)] = bt

    # the grid
    for (c, r), lvl in sorted(grid.items()):
        color = LEVEL_COLORS[lvl]
        x, y = px(c), SKY + px(r)
        rect = f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{color}"'
        if (c, r) in burn_at:
            b = burn_at[(c, r)]
            ts = [0, b - 0.01, b, b + 0.25, b + 0.6, b + 1.4, total]
            vals = [color, color, FIRE[0], FIRE[2], FIRE[3], EMBER, EMBER]
            out.append(rect + f'><animate attributeName="fill" {dur} calcMode="linear" '
                       f'values="{";".join(vals)}" keyTimes="{times(ts, total)}"/></rect>')
        else:
            out.append(rect + "/>")

    # burning: glow, flames and smoke on every hit square
    for (c, r), b in burn_at.items():
        cx, cy = px(c) + CELL / 2, SKY + px(r) + CELL / 2
        fl = [0, b - 0.01, b, b + 0.9, b + 1.6, total]
        out.append(
            f'<g transform="translate({cx},{cy})" opacity="0">'
            f'<animate attributeName="opacity" {dur} calcMode="linear" values="0;0;1;1;0;0" '
            f'keyTimes="{times(fl, total)}"/>'
            f'<circle r="11" fill="url(#glow)"/>'
            f'<g><animateTransform attributeName="transform" type="scale" values="0.85 1;1.1 1.3;0.95 0.9;1.05 1.2;0.85 1" '
            f'dur="0.35s" repeatCount="indefinite"/>'
            f'<polygon points="-5,5 -4,-2 -2,1 0,-9 2,0 4,-4 5,5" fill="{FIRE[2]}"/>'
            f'<polygon points="-3,5 -1,-2 0,-5 1,-2 3,5" fill="{FIRE[1]}"/>'
            f'<polygon points="-1.5,5 0,0 1.5,5" fill="{FIRE[0]}"/></g></g>')
        sm = [0, b + 0.5, b + 0.55, b + 2.2, total]
        out.append(
            f'<circle cx="{cx}" cy="{cy - 4}" r="3" fill="#6b6b70" opacity="0">'
            f'<animate attributeName="opacity" {dur} calcMode="linear" values="0;0;0.5;0;0" keyTimes="{times(sm, total)}"/>'
            f'<animate attributeName="cy" {dur} calcMode="linear" values="{cy - 4};{cy - 4};{cy - 4};{cy - 22};{cy - 22}" '
            f'keyTimes="{times(sm, total)}"/>'
            f'<animate attributeName="r" {dur} calcMode="linear" values="3;3;3;7;7" keyTimes="{times(sm, total)}"/>'
            f'</circle>')

    # fire breath: a cone from the mouth to every square in the column
    for bt, c, rows in burns:
        arrive = bt - 0.08
        hold = [k for k in keys if abs(k[0] - arrive) < 1e-6][0]
        mx, my = hold[1], hold[2]
        cones = []
        for r in rows:
            tx, ty = px(c) + CELL / 2, SKY + px(r) + CELL / 2
            cones.append(f'<polygon points="{mx},{my} {tx - 8},{ty + 2} {tx + 8},{ty + 2}" fill="{FIRE[3]}" opacity="0.55"/>'
                         f'<polygon points="{mx},{my} {tx - 5},{ty} {tx + 5},{ty}" fill="{FIRE[2]}"/>'
                         f'<polygon points="{mx},{my} {tx - 2},{ty} {tx + 2},{ty}" fill="{FIRE[0]}"/>')
        win = [0, arrive, arrive + 0.05, arrive + breath - 0.05, arrive + breath, total]
        out.append(
            f'<g opacity="0"><animate attributeName="opacity" {dur} calcMode="linear" values="0;0;1;1;0;0" '
            f'keyTimes="{times(win, total)}"/>'
            f'<g><animate attributeName="opacity" values="1;0.6;1;0.75;1" dur="0.2s" repeatCount="indefinite"/>'
            + "".join(cones) + '</g></g>')

    # the dragon
    pos = ";".join(f"{k[1]:.1f},{k[2]:.1f}" for k in keys)
    scl = ";".join(f"{k[3]:.3f}" for k in keys)
    out.append(
        f'<g><animateTransform attributeName="transform" type="translate" {dur} calcMode="spline" '
        f'keyTimes="{kt}" keySplines="{ease}" values="{pos}"/>'
        f'<g><animateTransform attributeName="transform" type="scale" {dur} calcMode="linear" '
        f'keyTimes="{kt}" values="{scl}"/>'
        f'<g><animateTransform attributeName="transform" type="translate" values="0,0;0,-2.5;0,0" '
        f'dur="0.9s" repeatCount="indefinite"/>'
        + sprite(BODY, 0, 0)
        # near wing, down stroke
        + f'<g><animate attributeName="opacity" values="0;1" dur="0.36s" calcMode="discrete" repeatCount="indefinite"/>'
        + sprite(WING_DOWN, 8, 7) + '</g>'
        # wing above the body (up stroke)
        + f'<g><animate attributeName="opacity" values="1;0" dur="0.36s" calcMode="discrete" repeatCount="indefinite"/>'
        + sprite(WING_UP, 7, -3) + '</g>'
        # small flame always flickering at the mouth
        + f'<g><animate attributeName="opacity" values="1;0.3;0.9;0.4;1" dur="0.5s" repeatCount="indefinite"/>'
        f'<polygon points="0,-1 6,-3 4,0 8,1 4,2 6,4 0,1" fill="{FIRE[1]}"/></g>'
        '</g></g></g>')

    out.append("</svg>")
    return "\n".join(out)


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: fire_dragon.py <github-user> <output.svg>")
    user, output = sys.argv[1], sys.argv[2]
    grid = to_grid(load_days(user))
    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        f.write(build_svg(grid))
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
