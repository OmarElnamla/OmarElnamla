#!/usr/bin/env python3
"""Draws the two animated pictures on my GitHub profile.

banner.svg   a misty medieval scene with my name
serpent.svg  a serpent that eats my contribution squares and grows with each one

Usage: python profile_art.py <github-user> <output-folder>
Uses GITHUB_TOKEN (GraphQL) when set, otherwise reads the public calendar page.
Standard library only.
"""
import datetime as dt
import heapq
import json
import math
import os
import random
import re
import sys
import urllib.request

INK, BONE, RED = "#0e1415", "#ece6d8", "#b2382c"
FOOD = ["#151b23", "#033a16", "#196c2e", "#2ea043", "#56d364"]   # empty to busiest
W = 860
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


# ---- contributions ----------------------------------------------------------
def from_graphql(user, token):
    query = ("query($u:String!){user(login:$u){contributionsCollection{"
             "contributionCalendar{weeks{contributionDays{date contributionLevel}}}}}}")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-art"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [(d["date"], LEVELS.get(d["contributionLevel"], 0))
            for w in cal["weeks"] for d in w["contributionDays"]]


def from_page(user):
    req = urllib.request.Request(f"https://github.com/users/{user}/contributions",
                                 headers={"User-Agent": "profile-art"})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "replace")
    days = []
    for tag in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", html):
        date = re.search(r'data-date="([\d-]+)"', tag)
        level = re.search(r'data-level="(\d)"', tag)
        if date and level:
            days.append((date.group(1), int(level.group(1))))
    return days


def load_grid(user):
    """Return {(week, weekday): level} with Sunday as weekday 0, and the first Sunday."""
    days, token = None, os.environ.get("GITHUB_TOKEN")
    if token:
        try:
            days = from_graphql(user, token)
        except Exception as e:
            print(f"GraphQL failed ({e}); using the public page", file=sys.stderr)
    days = days or from_page(user)
    if not days:
        sys.exit("no contribution data found")
    parsed = sorted((dt.date.fromisoformat(d), lvl) for d, lvl in days)
    first = parsed[0][0]
    sunday = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    return {((d - sunday).days // 7, (d.weekday() + 1) % 7): lvl for d, lvl in parsed}, sunday


# ---- scenery ----------------------------------------------------------------
def pts(p):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in p) + "Z"


def box(x, w, h, y=0):
    return f"M{x - w / 2:.1f} {y}v{-h}h{w}v{h}z"


def tower(x, w, h, roof=0):
    d = box(x, w, h) + box(x, w * 1.25, 7, -h)
    n = w * 1.25 / 7
    for i in range(4):
        d += box(x - w * .625 + n * (2 * i + .5), n, 5, -h - 7)
    if roof:
        d += pts([(x - w * .6, -h - 7), (x, -h - 7 - roof), (x + w * .6, -h - 7)])
    return d


def castle():
    d = box(0, 300, 58)
    for i in range(18):
        d += box(-145 + i * 17, 9, 8, -58)
    for t in [(-150, 38, 104), (150, 40, 96, 58), (-82, 34, 140, 64), (-10, 104, 138),
              (38, 46, 206), (20, 24, 238, 46), (84, 32, 150, 70), (-36, 18, 172, 44)]:
        d += tower(*t)
    return d


def hills(y, a, seed, base, step=54, width=W):
    r = random.Random(seed)
    p = [(-10, base)]
    x = -10
    while x < width + step:
        n = math.sin(x * .011 + seed) * .5 + math.sin(x * .027 + seed * 2) * .3 + (r.random() - .5) * .5
        p.append((x, y - a * (.5 + n * .6)))
        x += step
    return pts(p + [(width + 70, base)])


def flag(x, y, w, h, color, delay=0):
    def shape(s):
        return (f"M{x} {y}Q{x - w * .3:.1f} {y - s:.1f} {x - w * .55:.1f} {y + s * .6:.1f}T{x - w} {y + s:.1f}"
                f"L{x - w * .76:.1f} {y + h * .5:.1f}L{x - w} {y + h + s:.1f}"
                f"Q{x - w * .72:.1f} {y + h - s:.1f} {x - w * .45:.1f} {y + h + s * .5:.1f}T{x} {y + h}Z")
    s = h * .2
    return (f'<path fill="{color}" d="{shape(s)}"><animate attributeName="d" dur="2.6s" begin="{-delay}s" '
            f'repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1" '
            f'values="{shape(s)};{shape(-s)};{shape(s)}"/></path>')


SOLDIER = ("M-9-84L-3-88 7-87 12-82 10-56 16-28 9-26 18-2 26-2 26 2 10 2 2-26-4-26-16-2-8-2-8 2-25 2-14-28-9-56Z"
           "M-8-83L-5-97-3-105 4-111 9-103 11-96 12-84ZM5-82Q14-90 23-82 24-62 14-41 4-62 5-82Z")
SPEAR = "M8-30L31-150 29-151 34-166 36-150 34-149 11-30Z"
HORSE = ("M-60-84C-40-98-10-86 14-90 28-94 38-112 50-130 54-138 62-141 67-139L68-147 73-138C82-131 90-118 96-110 "
         "98-103 91-100 86-103 80-108 74-112 69-113 63-106 58-92 54-76L52-34 36-26 24-50-22-50-38-26-58-30-63-78Z"
         "M-60-84C-78-90-88-70-86-38-78-52-72-64-62-70Z"
         "M36-40L44-2 51-2 51 2 39 2 28-40ZM26-40L31-2 38-2 38 2 26 2 18-40ZM-36-44L-41-2-34-2-34 2-47 2-50-44Z"
         "M-46-44L-57-2-50-2-50 2-63 2-58-44Z"
         "M-1-124L-12-122-29-100-40-72-20-78-10-88 8-88 10-119ZM1-134A6.5 8 0 1 1 1-133ZM-8-121L-5-142 4-151 12-134 12-121Z"
         "M8-62L9-200 12-200 12-62ZM-6-92L10-88 16-52 6-50Z")


def rider(color, shift=""):
    parts = "".join(f'<path d="M{p}"/>' for p in HORSE.split("M")[1:])
    return f'<g fill="{color}" {shift}>{parts}</g>'


def mist(y, h, dur, opacity):
    return (f'<g opacity="{opacity}"><ellipse cx="200" cy="{y}" rx="420" ry="{h}" fill="url(#m)"/>'
            f'<ellipse cx="760" cy="{y + 6}" rx="380" ry="{h}" fill="url(#m)"/>'
            f'<animateTransform attributeName="transform" type="translate" dur="{dur}s" repeatCount="indefinite" '
            f'values="-60 0;60 0;-60 0"/></g>')


def army(x0, x1, y, scale, color, seed, facing=1):
    r, out, x = random.Random(seed), [], x0
    while x < x1:
        s = scale * r.uniform(.94, 1.06)
        out.append(f'<use href="#s{1 if r.random() < .6 else 0}" '
                   f'transform="translate({x:.1f} {y + r.uniform(-1.5, 1.5):.1f}) scale({s * facing:.3f} {s:.3f})"/>')
        x += scale * r.uniform(34, 50)
    return (f'<g fill="{color}">{"".join(out)}<animateTransform attributeName="transform" type="translate" '
            f'dur="{r.uniform(3, 4):.1f}s" repeatCount="indefinite" values="0 0;{2.4 * facing} -.8;0 0"/></g>')


DEFS = (f'<g id="s0"><path d="{SOLDIER}"/></g><g id="s1"><path d="{SOLDIER}{SPEAR}"/></g>'
        '<radialGradient id="m"><stop stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>')


def banner():
    h = 340
    birds = "".join(
        f'<path d="M-8-3L-2 0 0 1.5 2 0 8-3" fill="none" stroke="#59635f" stroke-width="1.6">'
        f'<animateMotion dur="{d}s" begin="-{b}s" repeatCount="indefinite" path="M{x} {y}q90-46 180 0t-180 0"/></path>'
        for d, b, x, y in [(17, 0, 560, 70), (21, 5, 600, 92), (19, 9, 530, 104), (24, 3, 640, 58)])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="Omar Elnamla">
<defs>{DEFS}<linearGradient id="k" x2="0" y2="1"><stop stop-color="#869c9d"/><stop offset=".75" stop-color="#e2e1d3"/></linearGradient>
<radialGradient id="u"><stop stop-color="#fffaf0"/><stop offset=".16" stop-color="#fff6e4" stop-opacity=".7"/><stop offset="1" stop-color="#fff6e4" stop-opacity="0"/></radialGradient>
<clipPath id="c"><rect width="{W}" height="{h}" rx="10"/></clipPath></defs><g clip-path="url(#c)">
<path fill="url(#k)" d="M0 0h{W}v{h}H0z"/><circle cx="560" cy="110" r="150" fill="url(#u)"/>
<path fill="#c0c5bd" d="{hills(206, 74, 1, h, 66)}"/><path fill="#a9b0a9" d="{hills(222, 50, 4, h)}"/>
<g transform="translate(640 226) scale(.74)" fill="#8a928d"><path d="M-330 60C-210 40-190-4-150-4H150C200 0 240 44 340 60Z"/><path d="{castle()}"/></g>
{flag(660, 43, 20, 10, RED, .4)}{birds}{mist(232, 26, 31, .8)}
<path fill="#6f7975" d="{hills(252, 10, 7, h, 80)}"/>{army(20, W, 262, .2, "#59635f", 3)}{mist(264, 18, 23, .6)}
<path fill="#39423f" d="{hills(282, 6, 9, h, 90)}"/>
{army(330, 560, 299, .5, "#1a2222", 5)}{army(602, W + 30, 299, .5, "#1a2222", 8, -1)}
<path stroke="#151c1d" stroke-width="2" d="M470 300V206M716 300V206M806 300V206"/>{flag(470, 207, 32, 18, RED)}{flag(716, 207, 32, 18, "#5d6663", 1)}{flag(806, 207, 32, 18, "#5d6663", .6)}
<path fill="{INK}" d="M0 299Q240 294 470 299T{W} 298V{h}H0Z"/>
<g transform="translate(214 300) scale(.68)">{rider("#dcdacd", 'transform="translate(1.6 -1.6)"')}{rider(INK)}</g>{flag(221, 165, 46, 23, RED, .8)}
<text x="36" y="94" fill="{INK}" font-family="Georgia,'Times New Roman',serif" font-size="70" textLength="430">Omar Elnamla</text>
<text x="39" y="124" fill="{INK}" font-family="Georgia,'Times New Roman',serif" font-size="18">Business and systems analysis</text>
</g></svg>'''


# ---- serpent ----------------------------------------------------------------
PITCH, CELL, GX, GY = 13.2, 10.2, 97, 187              # the size of GitHub's own calendar


def centre(c, r):
    return GX + c * PITCH, GY + r * PITCH


def go(path, target):
    """Walk to the target square by square, never doubling straight back."""
    while path[-1] != target:
        (pc, pr), (c, r) = path[-2], path[-1]
        ahead, back = (c - pc, r - pr), (pc, pr)
        want = []
        if target[0] != c:
            want.append((c + (1 if target[0] > c else -1), r))
        if target[1] != r:
            want.append((c, r + (1 if target[1] > r else -1)))
        want = [p for p in want if p != back]
        if not want:                                     # the target is right behind: turn first
            want = [(c, r + (1 if r < 3 else -1))] if ahead[0] else [(c + (1 if c < 3 else -1), r)]
        path.append(want[0])
        yield path[-1]


def nearest(path, goals, avoid):
    """Shortest way to any goal: no doubling back, and around squares saved for later."""
    cols, body = max(c for c, _ in avoid["grid"]), set(path[-14:])
    heap, seen = [(0, path[-1], path[-2], ())], set()
    while heap:
        cost, at, was, way = heapq.heappop(heap)
        if at in goals and way:
            return way
        if (at, was) in seen:
            continue
        seen.add((at, was))
        for dc, dr in ((1, 0), (0, 1), (0, -1), (-1, 0)):
            to = (at[0] + dc, at[1] + dr)
            if to == was or not (-4 <= to[0] <= cols + 1 and -1 <= to[1] <= 7):
                continue
            turn = (at[0] - was[0], at[1] - was[1]) != (dc, dr)
            price = 1 + .2 * turn + 30 * (to in avoid["later"]) + 3 * (to in body)
            heapq.heappush(heap, (cost + price, to, at, way + (to,)))


def route(grid):
    """Eat the quietest days first and the busiest last. Returns cells and bites."""
    path, bites = [(-4, 3), (-3, 3)], []                 # a bite is (step, cell, level)
    for level in range(1, 5):
        left = {p for p, lvl in grid.items() if lvl == level}
        later = {p for p, lvl in grid.items() if lvl > level}
        while left:
            path.extend(nearest(path, left, {"grid": grid, "later": later}))
            left.discard(path[-1])
            bites.append((len(path) - 1, path[-1], level))
    return path, bites


def serpent(grid, sunday):
    h = 310
    path, bites = route(grid)
    cols = max(c for c, _ in grid) + 1
    n = len(bites)
    first, piece = 46.0, min(PITCH, 420 / max(1, n))     # his own grey tail, then one piece per bite
    last = first + n * piece
    c, r = path[-1]
    lap = 6 if r < 3 else 0                              # one lap to show how big it got
    for stop in [(min(c, cols - 1), lap), (3, lap), (3, 3), (cols + 4 + math.ceil(last / PITCH), 3)]:
        list(go(path, stop))

    # soft corners are a little shorter than square ones, so measure the real distance
    rad, dist = 6.5, [0.0]
    for k in range(1, len(path)):
        bend = 0
        if k + 1 < len(path):
            a, b, e = path[k - 1:k + 2]
            bend = (b[0] - a[0] != e[0] - b[0]) or (b[1] - a[1] != e[1] - b[1])
        dist.append(dist[-1] + PITCH - (rad * .3768 if bend else 0))
    total = dist[-1]
    seconds = min(90, max(18, total / 92))
    dur = f'dur="{seconds:.2f}s" repeatCount="indefinite"'

    # his tail waits while his head moves on, so each new piece appears behind the head
    eaten = {cell: dist[i] / total for i, cell, _ in bites}
    times, lengths, grown, group = [0.0], [first], 0.0, math.ceil(n / 40)
    for k, (i, _, level) in enumerate(bites, 1):
        start = max(dist[i], grown)
        grown = start + piece
        if group == 1:
            if start / total > times[-1] + .0002:
                times.append(start / total)
                lengths.append(first + (k - 1) * piece)
        elif k % group and k < n and bites[k][2] == level:
            continue
        times.append(grown / total)
        lengths.append(first + k * piece)
    times.append(1.0)
    lengths.append(last)
    growth = [(v - first) / max(1, last - first) for v in lengths]
    kt = ";".join(f"{t:.4f}" for t in times)

    # straight runs joined by soft corners, so the body bends like a snake
    xy = [centre(*p) for p in path]
    d = f"M{xy[0][0]:.1f} {xy[0][1]:.1f}"
    for a, b, e in zip(xy, xy[1:], xy[2:]):
        if abs((b[0] - a[0]) * (e[1] - b[1]) - (b[1] - a[1]) * (e[0] - b[0])) > 1:
            u = [(b[j] - a[j]) / PITCH for j in (0, 1)]
            v = [(e[j] - b[j]) / PITCH for j in (0, 1)]
            d += (f"L{b[0] - u[0] * rad:.1f} {b[1] - u[1] * rad:.1f}"
                  f"Q{b[0]:.1f} {b[1]:.1f} {b[0] + v[0] * rad:.1f} {b[1] + v[1] * rad:.1f}")
    d += f"L{xy[-1][0]:.1f} {xy[-1][1]:.1f}"

    def body(color, tail, thin, thick):
        """One layer, from the head back to 'tail' pixels before the end of the body."""
        ln = [max(0, v - tail) for v in lengths]
        far = total * 2
        arr = ";".join(f"{v:.1f} {far:.0f}" for v in ln)
        off = ";".join(f"{v - t * total:.1f}" for v, t in zip(ln, times))
        wid = ";".join(f"{thin + (thick - thin) * g:.2f}" for g in growth)
        return (f'<use href="#r" stroke="{color}" stroke-width="{thin}" stroke-dasharray="{ln[0]:.1f} {far:.0f}" stroke-dashoffset="{ln[0]:.1f}">'
                f'<animate attributeName="stroke-dasharray" {dur} keyTimes="{kt}" values="{arr}"/>'
                f'<animate attributeName="stroke-dashoffset" {dur} keyTimes="{kt}" values="{off}"/>'
                f'<animate attributeName="stroke-width" {dur} keyTimes="{kt}" values="{wid}"/></use>')

    squares, words = [], []
    for i, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        words.append(f'<text x="{GX - 36}" y="{GY + i * PITCH + 4:.1f}">{name}</text>')
    for week in range(cols - 2):                         # a month is named above the week it starts in
        for day in (sunday + dt.timedelta(days=week * 7 + i) for i in range(7)):
            if day.day == 1:
                words.append(f'<text x="{GX + week * PITCH - CELL / 2:.1f}" y="{GY - 12}">{day:%b}</text>')
    end = GX + (cols - 1) * PITCH + CELL / 2
    words.append(f'<text x="{end - 103:.1f}" y="298" text-anchor="end">Less</text><text x="{end:.1f}" y="298" text-anchor="end">More</text>')
    key = "".join(f'<rect x="{end - 97 + i * PITCH:.1f}" y="289" fill="{f}"/>' for i, f in enumerate(FOOD))
    for (col, row), lvl in sorted(grid.items()):
        x, y = centre(col, row)
        at = f'x="{x - CELL / 2:.1f}" y="{y - CELL / 2:.1f}"'
        squares.append(f'<rect {at} fill="{FOOD[0]}"/>')
        if lvl:
            t = eaten[(col, row)]
            squares.append(
                f'<rect {at} fill="{FOOD[lvl]}"><animate attributeName="opacity" {dur} '
                f'keyTimes="0;{max(t - .002, .0001):.4f};{min(t + .002, .97):.4f};.98;1" values="1;1;0;0;1"/></rect>')

    sizes = ";".join(f"{.74 + .4 * g:.3f}" for g in growth)
    eye = lambda y: (f'<circle cx="3.6" cy="{y}" r="2.7" fill="#fbfaf2"/><circle cx="4.3" cy="{y * .96}" r="1.7" fill="{INK}"/>'
                     f'<circle cx="4.9" cy="{y * .96 - .6}" r=".55" fill="#fff"/>')
    # bands of colour: everything eaten at one level sits together, the newest by the head
    bands, hues, was = [], [(0, "#8b98a5")], "#8b98a5"
    for level in range(1, 5):
        at = [k for k, b in enumerate(bites) if b[2] == level]
        if at:
            bands.append((FOOD[level], first + at[0] * piece))
            t = eaten[bites[at[0]][1]]
            hues += [(t, was), (t + .003, FOOD[level])]
            was = FOOD[level]
    hues.append((1, was))
    shade = (f'<animate attributeName="fill" {dur} keyTimes="{";".join(f"{t:.4f}" for t, _ in hues)}" '
             f'values="{";".join(v for _, v in hues)}"/>')
    head = f'''<g><animateMotion {dur} rotate="auto" calcMode="linear"><mpath href="#r"/></animateMotion><g>
<animateTransform attributeName="transform" type="scale" {dur} keyTimes="{kt}" values="{sizes}"/>
<path d="M11 0H16.5L19-1.6M16.5 0L19 1.6" fill="none" stroke="#e88f86" stroke-width="1.1" stroke-linecap="round"><animate attributeName="opacity" dur="3.2s" repeatCount="indefinite" keyTimes="0;.7;.76;.94;1" values="0;0;1;1;0"/></path>
<path d="M-9-5.2C-5-8.6 4-8.8 9-5.4 13-2.6 13 2.6 9 5.4 4 8.8-5 8.6-9 5.2" fill="#8b98a5" stroke="#4d6b58" stroke-width="1">{shade}</path>
<path d="M-7-2.6C-2-4.4 5-3.6 9-1.4 5-1.8-2-1.6-7 0Z" fill="#fff" opacity=".28"/>{eye(-4.7)}{eye(4.7)}
<circle cx="10.4" cy="-1.5" r=".5" fill="#12262a"/><circle cx="10.4" cy="1.5" r=".5" fill="#12262a"/></g></g>'''

    # dark edge, a grey tail that narrows to a point, the bands, a light along the back
    layers = "".join(body("#4d6b58", 38 * t, 2.6 + 5 * t, 3.6 + 8.4 * t) for t in (0, .33, .66, 1))
    layers += "".join(body("#8b98a5", 38 * t, 1.2 + 4.6 * t, 1.8 + 8.2 * t) for t in (0, .17, .33, .5, .66, .83, 1))
    layers += "".join(body(color, tail + 4, 5.8, 10) for color, tail in bands)
    layers += f'<g opacity=".3">{body("#fff", 20, 1.2, 2.4)}</g>'
    lit = "".join(f'<path fill="#ffd88f" d="M{x} {y}h3v6h-3z"/>' for x, y in
                  [(36, -190), (36, -160), (-84, -128), (82, -138), (-14, -120), (8, -120)])
    stars = "".join(f'<circle cx="{(i * 197) % W}" cy="{(i * 53) % 84 + 6}" r="{.6 + i % 3 * .3:.1f}"/>' for i in range(46))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="A snake eats my GitHub contributions, quietest days first, and grows a piece in the colour of each one">
<defs>{DEFS}<path id="r" pathLength="{total:.1f}" d="{d}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
<linearGradient id="k" x2="0" y2="1"><stop stop-color="#101c2a"/><stop offset=".5" stop-color="#4f7180"/></linearGradient>
<clipPath id="c"><rect width="{W}" height="{h}" rx="10"/></clipPath>
<radialGradient id="o"><stop stop-color="#e9f0ea" stop-opacity=".5"/><stop offset="1" stop-color="#e9f0ea" stop-opacity="0"/></radialGradient></defs><g clip-path="url(#c)">
<path fill="url(#k)" d="M0 0h{W}v{h}H0z"/><g fill="#e6eee8" opacity=".7">{stars}</g><circle cx="196" cy="46" r="76" fill="url(#o)"/><circle cx="196" cy="46" r="15" fill="#eef1e6"/><path fill="#3a5967" d="{hills(104, 44, 2, h, 60)}"/>
<g transform="translate(650 126) scale(.37)" fill="#2a4350"><path d="M-330 60C-210 40-190-4-150-4H150C200 0 240 44 340 60Z"/><path d="{castle()}"/>{lit}</g>
{mist(126, 16, 27, .18)}<path fill="#1f323b" d="{hills(136, 10, 6, h, 80)}"/>{army(-6, W, 146, .22, "#131f25", 4)}
{flag(150, 112, 18, 10, RED)}{flag(420, 112, 18, 10, RED, 1)}<path stroke="#131f25" stroke-width="1.4" d="M150 148V111M420 148V111"/>
<path fill="{INK}" d="M0 148Q220 143 430 148T{W} 147V{h}H0Z"/>
<g fill="#c9d1d9" font-size="11.5" font-family="-apple-system,'Segoe UI',Helvetica,Arial,sans-serif">{"".join(words)}</g>
<g stroke="#fff" stroke-opacity=".05">{("".join(squares) + key).replace("<rect ", f'<rect width="{CELL}" height="{CELL}" rx="2" ')}</g>
<g>{layers}</g>
{head}</g></svg>'''


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: profile_art.py <github-user> <output-folder>")
    user, folder = sys.argv[1:]
    os.makedirs(folder, exist_ok=True)
    for name, svg in (("banner", banner()), ("serpent", serpent(*load_grid(user)))):
        with open(os.path.join(folder, f"{name}.svg"), "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"wrote {name}.svg, {len(svg) // 1024} KB")


if __name__ == "__main__":
    main()
