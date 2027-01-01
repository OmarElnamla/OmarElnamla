#!/usr/bin/env python3
"""Draws the project cards, tool banners and closing scene for my GitHub profile.

Usage: python profile_cards.py <output-folder>
"""
import os
import sys

from profile_art import BONE, DEFS, INK, RED, W, army, box, castle, flag, hills, mist, pts, rider, tower

SERIF = "font-family=\"Georgia,'Times New Roman',serif\""
SANS = "font-family=\"-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\""
ROCK = '<path d="M-330 60C-210 40-190-4-150-4H150C200 0 240 44 340 60Z"/>'


def cone(x, w, y, h):
    return pts([(x - w / 2, -y), (x, -y - h), (x + w / 2, -y)])


def guildhall():
    d = box(0, 560, 44) + box(0, 214, 104) + pts([(-118, -103), (-96, -172), (96, -172), (118, -103)])
    for x in (-210, 214):
        d += tower(x, 30, 78)
    for x in (-107, 107):
        d += box(x, 14, 138) + cone(x, 20, 137, 34)
    d += tower(0, 42, 262) + box(0, 26, 296) + cone(0, 34, 295, 70)
    for x, w, h in [(-166, 44, 84), (166, 48, 92), (-252, 40, 66), (256, 40, 70)]:
        for q in range(4):
            d += box(x, w * (1 - q * .25), h + 10 + q * 11)
    return d


def market():
    d = box(0, 600, 42)
    for i in range(17):
        x, w, h = -250 + i * 31, 36 + i * 7 % 15, 64 + i * 29 % 42
        d += box(x, w, h) + cone(x, w + 10, h - 1, 28 + i * 13 % 22)
    d += box(58, 40, 150) + cone(58, 46, 149, 104)
    for x in (-150, -52, 52, 160):
        d += tower(x, 32, 76, 40 if abs(x) == 52 else 0)
    return d


def library():
    d = ""
    for i in range(-12, 12):                              # a bridge, drawn as piers and arches
        x = i * 56
        d += (f"M{x} 20V-98H{x + 56}V20H{x + 47}V-44A19 19 0 0 0 {x + 9}-44V20Z")
    d += box(20, 300, 120, -90) + box(20, 216, 202) + pts([(-98, -201), (-64, -240), (104, -240), (138, -201)])
    d += tower(20, 64, 304) + box(20, 40, 336) + cone(20, 48, 335, 54)
    for x in (-112, 152):
        d += tower(x, 40, 222, 40)
    for x in (-50, 90):
        d += box(x, 16, 258) + cone(x, 22, 257, 34)
    return d


def siege():
    d = ROCK[9:-3]
    for x, s, a in [(-150, 1.1, 0), (40, 1.45, 1), (210, 1, 0)]:
        def p(*q):
            return pts([(x + u * s, -4 + v * s) for u, v in q])
        d += p((-50, 0), (50, 0), (50, -8), (-50, -8)) + p((-42, 0), (-34, 0), (4, -92), (-4, -92))
        d += p((42, 0), (34, 0), (-4, -92), (4, -92))
        d += (p((-34, -66), (-30, -60), (96, -142), (92, -148)) + p((-50, -66), (-20, -66), (-24, -38), (-46, -38)) if a else
              p((34, -66), (30, -60), (-96, -142), (-92, -148)) + p((50, -66), (20, -66), (24, -38), (46, -38)))
    return d


CARDS = [
    ("etiqa", "Etiqa eMoney", ["Requirements for an insurer's digital", "payout system. Team coursework."],
     ("#8e9b98", "#ece3cd"), ("#b9bcb0", "#8f958d", "#6d756f"), "#1a2222", guildhall, .32),
    ("meranti", "Arked Meranti", ["Online ordering for a food court", "at UTM. Course project."],
     ("#a1987f", "#f2d596"), ("#d2b374", "#a08d60", "#7b6c49"), "#211d14", market, .45),
    ("coretaqwa", "CoreTaqwa", ["My own learning app in Arabic", "and English. In testing on Android."],
     ("#4a3b43", "#e2935c"), ("#b06d4a", "#7e4d3c", "#57372f"), "#1d1413", library, .3),
    ("platera", "PLATERA", ["Meals planned from surplus food.", "I test its AI independently."],
     ("#2a2431", "#a95a45"), ("#7d4439", "#522f2e", "#3a2325"), "#170f11", siege, .52),
]


def card(title, lines, sky, tones, men, building, scale):
    w, h = 420, 236
    rows = "".join(f'<text x="22" y="{200 + i * 20}" fill="#c9d0cb" {SANS} font-size="15">{t}</text>' for i, t in enumerate(lines))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}">
<defs>{DEFS}<linearGradient id="k" x2="0" y2="1"><stop stop-color="{sky[0]}"/><stop offset=".62" stop-color="{sky[1]}"/></linearGradient>
<radialGradient id="u"><stop stop-color="#fff8e8" stop-opacity=".9"/><stop offset=".2" stop-color="#fff4dc" stop-opacity=".5"/><stop offset="1" stop-color="#fff4dc" stop-opacity="0"/></radialGradient>
<clipPath id="c"><rect width="{w}" height="{h}" rx="10"/></clipPath></defs><g clip-path="url(#c)">
<path fill="url(#k)" d="M0 0h{w}v{h}H0z"/><circle cx="150" cy="54" r="80" fill="url(#u)"/>
<path fill="{tones[0]}" d="{hills(112, 46, len(title), h, 44, w)}"/>
<g transform="translate(292 126) scale({scale})" fill="{tones[1]}"><path d="{building()}"/></g>{mist(128, 14, 24, .45)}
<path fill="{tones[2]}" d="{hills(136, 8, 5, h, 60, w)}"/>{army(-4, w, 148, .24, men, len(title))}
<path stroke="{men}" stroke-width="1.6" d="M62 150V104"/>{flag(62, 105, 24, 13, RED)}
<path fill="{INK}" d="M0 149Q110 145 220 149T{w} 148V{h}H0Z"/>
<text x="21" y="178" fill="{BONE}" {SERIF} font-size="25">{title}</text>{rows}</g></svg>'''


TOOLS = [
    ("requirements", "Requirements", ["Interviews", "Surveys", "Use cases", "URD, SRS"], "#a83428"),
    ("modelling", "Modelling", ["BPMN", "UML", "ERDs", "Figma"], "#2f5d62"),
    ("data", "Data", ["SQL", "Alteryx", "Tableau"], "#a83428"),
    ("code", "Code", ["Java, C#, C++", "PHP", "JavaScript", "TypeScript"], "#2f5d62"),
    ("teamwork", "Teamwork", ["Jira", "Trello", "Git"], "#a83428"),
]


def pennant(title, items, color, delay):
    w, h = 160, 214
    rows = "".join(f'<text x="80" y="{92 + i * 23}" fill="#f6efe2" {SANS} font-size="15.5" text-anchor="middle">{t}</text>'
                   for i, t in enumerate(items))

    def cloth(s):
        return (f"M18 22H142Q{144 + s} 110 {142 + s * 1.6:.1f} 200L{80 + s * 1.4:.1f} 176L{18 + s * 1.6:.1f} 200Q{20 + s} 110 18 22Z")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}: {", ".join(items)}">
<defs><linearGradient id="g"><stop stop-color="#000" stop-opacity=".26"/><stop offset=".22" stop-color="#fff" stop-opacity=".1"/><stop offset=".5" stop-color="#000" stop-opacity=".1"/><stop offset=".76" stop-color="#fff" stop-opacity=".09"/><stop offset="1" stop-color="#000" stop-opacity=".28"/></linearGradient></defs>
{"".join(f'<path fill="{f}" d="{cloth(0)}"><animate attributeName="d" dur="6s" begin="-{delay}s" repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1" values="{cloth(-2)};{cloth(2)};{cloth(-2)}"/></path>' for f in (color, "url(#g)"))}
<path d="M8 20H152" stroke="#6b5138" stroke-width="7" stroke-linecap="round"/><path d="M8 18.4H152" stroke="#a5835b" stroke-width="2" stroke-linecap="round"/>
<text x="80" y="58" fill="#fff" {SERIF} font-size="17.5" text-anchor="middle">{title}</text><path d="M56 69H104" stroke="#f6efe2" stroke-opacity=".5"/>{rows}</svg>'''


def closing():
    h = 190
    stars = "".join(f'<circle cx="{(i * 181) % W}" cy="{(i * 47) % 96 + 5}" r="{.6 + i % 3 * .3:.1f}"/>' for i in range(54))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="A rider looks towards a beacon tower at night">
<defs>{DEFS}<linearGradient id="k" x2="0" y2="1"><stop stop-color="#0c1522"/><stop offset=".8" stop-color="#4b6a7b"/></linearGradient>
<radialGradient id="f"><stop stop-color="#ffb566" stop-opacity=".95"/><stop offset=".3" stop-color="#ffa550" stop-opacity=".35"/><stop offset="1" stop-color="#ffa550" stop-opacity="0"/></radialGradient>
<clipPath id="c"><rect width="{W}" height="{h}" rx="10"/></clipPath></defs><g clip-path="url(#c)">
<path fill="url(#k)" d="M0 0h{W}v{h}H0z"/><g fill="#e6eee8" opacity=".7">{stars}</g><path fill="#365262" d="{hills(122, 52, 3, h, 60)}"/>
<g transform="translate(640 138) scale(.42)" fill="#223844">{ROCK}<path d="M-34 0L-24-196H24L34 0ZM-32-206H32V-194H-32Z{box(56, 40, 60)}{cone(56, 50, 59, 30)}{tower(-62, 60, 54)}"/></g>
<circle cx="640" cy="46" r="62" fill="url(#f)"><animate attributeName="r" dur="2.2s" repeatCount="indefinite" values="58;66;60;64;58"/></circle>
<path fill="#ffdca8" d="M636 52Q635 45 640 37 645 45 644 52Z"/>{mist(136, 16, 29, .22)}
<path fill="#1d2f38" d="{hills(146, 9, 6, h, 80)}"/>{army(330, W, 158, .3, "#121e24", 7)}
<path fill="{INK}" d="M0 160Q220 155 430 160T{W} 159V{h}H0Z"/><g transform="translate(190 162) scale(.5)">{rider("#8fa3a6", 'transform="translate(1.6 -1.6)"')}{rider(INK)}</g>{flag(195, 63, 34, 17, RED)}
</g></svg>'''


def main():
    folder = sys.argv[1]
    os.makedirs(folder, exist_ok=True)
    art = {f"card-{c[0]}": card(*c[1:]) for c in CARDS}
    art.update({f"tool-{t[0]}": pennant(*t[1:], i * 1.3) for i, t in enumerate(TOOLS)})
    art["closing"] = closing()
    for name, svg in art.items():
        with open(os.path.join(folder, f"{name}.svg"), "w", encoding="utf-8") as f:
            f.write(svg)
    print(f"wrote {len(art)} pictures")


if __name__ == "__main__":
    main()
