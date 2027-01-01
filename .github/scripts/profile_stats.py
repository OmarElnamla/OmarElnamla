#!/usr/bin/env python3
"""Draws my GitHub statistics and streak cards from live data.

Usage: GITHUB_TOKEN=... python profile_stats.py <github-user> <output-folder>
"""
import datetime as dt
import json
import os
import sys
import urllib.request

from profile_art import BONE, DEFS, INK, army, hills

SERIF = "font-family=\"Georgia,'Times New Roman',serif\""
SANS = "font-family=\"-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\""
GREEN, GOLD, SOFT = "#8fd2ac", "#f5d272", "#b7c4c2"


def ask(query, user, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    return data["data"]["user"]


def load(user, token):
    me = ask("query($u:String!){user(login:$u){createdAt pullRequests{totalCount} issues{totalCount}"
             "repositoriesContributedTo(contributionTypes:[COMMIT,ISSUE,PULL_REQUEST]){totalCount}"
             "repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{stargazerCount}}}}",
             user, token)
    years = range(int(me["createdAt"][:4]), dt.datetime.now(dt.timezone.utc).year + 1)
    parts = "".join(f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")'
                    "{totalCommitContributions contributionCalendar{weeks{contributionDays{date contributionCount}}}}" for y in years)
    found = ask("query($u:String!){user(login:$u){" + parts + "}}", user, token).values()
    days = {d["date"]: d["contributionCount"] for c in found
            for w in c["contributionCalendar"]["weeks"] for d in w["contributionDays"]}
    return {"days": days, "since": me["createdAt"][:10],
            "commits": sum(c["totalCommitContributions"] for c in found),
            "prs": me["pullRequests"]["totalCount"], "issues": me["issues"]["totalCount"],
            "repos": me["repositories"]["totalCount"], "helped": me["repositoriesContributedTo"]["totalCount"],
            "stars": sum(r["stargazerCount"] for r in me["repositories"]["nodes"])}


def streaks(days, today):
    """Return (current, longest), each as (length, first day, last day)."""
    active = sorted(dt.date.fromisoformat(d) for d, n in days.items() if n and d <= today.isoformat())
    best = run = (0, today, today)
    for d in active:
        run = (run[0] + 1, run[1], d) if run[0] and (d - run[2]).days == 1 else (1, d, d)
        best = max(best, run, key=lambda r: r[0])
    return (run if (today - run[2]).days <= 1 else (0, today, today)), best


def short(d, year=True):
    return f"{d:%b} {d.day}" + (f", {d.year}" if year else "")


def span(run):
    if run[0] < 2:
        return short(run[2])
    if (run[1].year, run[1].month) == (run[2].year, run[2].month):
        return f"{run[1]:%b} {run[1].day} to {run[2].day}, {run[2].year}"
    return f"{short(run[1], False)} to {short(run[2])}"


def frame(title, label, inside):
    w, h = 420, 212
    stars = "".join(f'<circle cx="{(i * 157 + len(title) * 9) % w}" cy="{(i * 41) % 130 + 6}" r="{.5 + i % 3 * .25:.2f}"/>' for i in range(26))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">
<defs>{DEFS}<linearGradient id="k" x2="0" y2="1"><stop stop-color="#101c2a"/><stop offset="1" stop-color="#22394a"/></linearGradient><clipPath id="c"><rect width="{w}" height="{h}" rx="10"/></clipPath></defs><g clip-path="url(#c)">
<path fill="url(#k)" d="M0 0h{w}v{h}H0z"/><g fill="#e6eee8" opacity=".4">{stars}</g><path fill="#1c303c" d="{hills(184, 16, len(title), h, 50, w)}"/>
{army(-4, w, 206, .2, "#121e25", len(title))}<path fill="{INK}" d="M0 205Q210 201 {w} 205V{h}H0Z"/>
<text x="24" y="37" fill="{BONE}" {SERIF} font-size="20">{title}</text>{inside}</g></svg>'''


def ring(x, y, r, color):
    around = 6.2832 * r
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{color}" stroke-width="6" stroke-linecap="round" '
            f'stroke-dasharray="{around:.1f} {around:.1f}" transform="rotate(-90 {x} {y})">'
            f'<animate attributeName="stroke-dasharray" dur="1.6s" values="0 {around:.1f};{around:.1f} {around:.1f}"/></circle>')


def text(x, y, size, color, words, more=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" {SANS} text-anchor="middle"{more}>{words}</text>'


def statistics(s, today):
    rows = [("Commits", s["commits"]), ("Pull requests", s["prs"]), ("Public repositories", s["repos"]),
            ("Contributed to", s["helped"]), ("Stars", s["stars"]), ("Issues", s["issues"])]
    rows = [(n, v) for n, v in rows if v][:5]              # a row appears once there is something to count
    step = 26 if len(rows) > 4 else 29
    out = "".join(f'<path fill="{GREEN}" d="M28 {70 + i * step - 9}l4.5 4.5-4.5 4.5-4.5-4.5z"/>'
                  f'<text x="44" y="{70 + i * step}" font-size="15.5" fill="{SOFT}" {SANS}>{n}</text>'
                  f'<text x="238" y="{70 + i * step}" font-size="15.5" font-weight="600" fill="{BONE}" {SANS} text-anchor="end">{v:,}</text>'
                  for i, (n, v) in enumerate(rows))
    start = (today - dt.timedelta(days=364)).isoformat()
    year = [n for d, n in s["days"].items() if start <= d <= today.isoformat()]
    out += (ring(330, 104, 50, GREEN) + text(330, 111, 28, BONE, f"{sum(year):,}", ' font-weight="600"')
            + text(330, 128, 11.5, SOFT, "past year"))
    return frame("My GitHub statistics", "GitHub statistics: " + ", ".join(f"{n} {v}" for n, v in rows), out)


def streak(s, today):
    now, best = streaks(s["days"], today)
    total = sum(n for d, n in s["days"].items() if d <= today.isoformat())
    first = dt.date.fromisoformat(s["since"])
    out = '<path d="M140 66V172M280 66V172" stroke="#3d5968"/>'
    for x, number, name, when in ((70, total, "Contributions", f"since {first:%b %Y}"), (350, best[0], "Longest streak", span(best))):
        out += (text(x, 112, 32, BONE, f"{number:,}", ' font-weight="600"') + text(x, 142, 14, GREEN, name)
                + text(x, 163, 11.5, SOFT, when))
    out += ring(210, 99, 33, GOLD) + text(210, 109, 28, BONE, now[0], ' font-weight="600"')
    out += (f'<circle cx="210" cy="64" r="12" fill="#172836"/><path fill="{GOLD}" d="M210 50C213 56 218 59 218 66A8 8 0 0 1 202 66C202 62 205 61 206 57 208 59 209 60 209 61 211 58 211 54 210 50Z">'
            '<animate attributeName="opacity" dur="2.4s" repeatCount="indefinite" values="1;.75;1;.85;1"/></path>')
    out += text(210, 155, 14, GOLD, "Current streak") + text(210, 174, 11.5, SOFT, span(now))
    return frame("My streak", f"{total} contributions, current streak {now[0]}, longest streak {best[0]}", out)


def main():
    user, folder = sys.argv[1:]
    s, today = load(user, os.environ["GITHUB_TOKEN"]), dt.datetime.now(dt.timezone.utc).date()
    os.makedirs(folder, exist_ok=True)
    for name, svg in (("stats", statistics(s, today)), ("streak", streak(s, today))):
        with open(os.path.join(folder, f"{name}.svg"), "w", encoding="utf-8") as f:
            f.write(svg)
    print("wrote stats.svg and streak.svg:", {k: v for k, v in s.items() if k != "days"})


if __name__ == "__main__":
    main()
