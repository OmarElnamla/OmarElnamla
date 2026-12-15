#!/usr/bin/env python3
"""Growing snake: draws a GitHub contribution grid as an animated SVG in which
a snake eats every square with contributions and grows one segment per square.

Usage: python growing_snake.py <github-user> <output.svg>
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
LEVEL_COLORS = ["#1f2124", "#3a2a1a", "#6b4a22", "#a06a28", "#c8862a"]
HEAD_COLOR = "#f2b552"
TAIL_COLOR = "#7a4f1c"
START_LENGTH = 3                          # segments before eating anything
STEP_MIN, STEP_MAX, TARGET_SECONDS = 0.05, 0.12, 24
END_HOLD_STEPS = 12                       # pause after the snake leaves

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


# ---- data -------------------------------------------------------------------
def fetch_graphql(user, token):
    query = """query($u:String!){user(login:$u){contributionsCollection{
      contributionCalendar{weeks{contributionDays{date contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "growing-snake"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], LEVELS.get(d["contributionLevel"], 0))
            for w in weeks for d in w["contributionDays"]]


def fetch_public_page(user):
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "growing-snake"})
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


# ---- path -------------------------------------------------------------------
def walk(a, b):
    """Grid steps from a to b (exclusive of a): columns first, then rows."""
    (c, r), (tc, tr) = a, b
    steps = []
    while c != tc:
        c += 1 if tc > c else -1
        steps.append((c, r))
    while r != tr:
        r += 1 if tr > r else -1
        steps.append((c, r))
    return steps


def plan(grid):
    cols = max(c for c, _ in grid) + 1
    targets = {p for p, lvl in grid.items() if lvl > 0}
    pos = (-1, 0)
    path = [pos]
    if not targets:  # nothing to eat: sweep across the grid
        for c in range(cols):
            rows = range(7) if c % 2 == 0 else range(6, -1, -1)
            for r in rows:
                path.append((c, r))
    remaining = set(targets)
    while remaining:
        nxt = min(remaining, key=lambda p: (abs(p[0] - pos[0]) + abs(p[1] - pos[1]), p))
        for step in walk(pos, nxt):
            path.append(step)
            remaining.discard(step)
        pos = nxt
    # leave the grid to the right, far enough for the whole tail to exit
    exit_len = START_LENGTH + len(targets) + 2
    last = path[-1]
    for i in range(1, cols - last[0] + exit_len):
        path.append((last[0] + i, last[1]))
    path += [path[-1]] * END_HOLD_STEPS
    return path, targets, cols


# ---- svg --------------------------------------------------------------------
def px(cell):
    return PAD + cell * (CELL + GAP)


def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def build_svg(grid):
    path, targets, cols = plan(grid)
    steps = len(path) - 1
    step = min(STEP_MAX, max(STEP_MIN, TARGET_SECONDS / steps))
    dur = f"{steps * step:.2f}s"

    # when each target is eaten, and how long the snake is at every step
    eaten_at, eaten, length = {}, 0, []
    for t, p in enumerate(path):
        if p in targets and p not in eaten_at:
            eaten_at[p] = t
            eaten += 1
        length.append(START_LENGTH + eaten)
    max_len = START_LENGTH + len(targets)

    width = px(cols) + PAD - GAP
    height = px(7) + PAD - GAP
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
           f'width="{width}" height="{height}">']

    # contribution squares; eaten ones go dark at the moment they are eaten
    for (c, r), lvl in sorted(grid.items()):
        color = LEVEL_COLORS[lvl]
        rect = (f'<rect x="{px(c)}" y="{px(r)}" width="{CELL}" height="{CELL}" '
                f'rx="2" fill="{color}"')
        if (c, r) in eaten_at:
            te = eaten_at[(c, r)] / steps
            out.append(rect + f'><animate attributeName="fill" dur="{dur}" '
                       f'repeatCount="indefinite" calcMode="discrete" '
                       f'values="{color};{LEVEL_COLORS[0]};{color}" '
                       f'keyTimes="0;{te:.5f};1"/></rect>')
        else:
            out.append(rect + "/>")

    # snake: tail segments drawn first so the head stays on top
    for k in reversed(range(max_len)):
        xs, ys, op = [], [], []
        for t in range(steps + 1):
            src = path[max(t - k, 0)]
            xs.append(str(px(src[0])))
            ys.append(str(px(src[1])))
            op.append("1" if t - k >= 0 and k < length[t] else "0")
        color = HEAD_COLOR if k == 0 else mix(HEAD_COLOR, TAIL_COLOR, k / max(max_len - 1, 1))
        inset = 0 if k == 0 else 1
        size = CELL - 2 * inset
        anim = f'dur="{dur}" repeatCount="indefinite"' 
        out.append(
            f'<g><rect width="{size}" height="{size}" rx="{3 if k == 0 else 2}" '
            f'fill="{color}" transform="translate({inset},{inset})">'
            f'<animate attributeName="x" {anim} calcMode="linear" values="{";".join(xs)}"/>'
            f'<animate attributeName="y" {anim} calcMode="linear" values="{";".join(ys)}"/>'
            f'<animate attributeName="opacity" {anim} calcMode="linear" values="{";".join(op)}"/>'
            f'</rect></g>')

    out.append("</svg>")
    return "\n".join(out)


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: growing_snake.py <github-user> <output.svg>")
    user, output = sys.argv[1], sys.argv[2]
    grid = to_grid(load_days(user))
    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        f.write(build_svg(grid))
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
