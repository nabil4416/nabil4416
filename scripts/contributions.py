"""Render the contribution calendar using an original animated maze-chase rover.
No dependencies, no private repository names, no third-party action.
"""
import argparse
import datetime as dt
import html
import json
import os
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "contributions.svg"
QUERY = """query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays {
          date contributionCount weekday
      } } }
    }
  }
}"""


def fetch(login):
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("GH_TOKEN is required for live generation")
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-v2-calendar"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("GitHub GraphQL returned errors; existing graphic preserved")
    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def demo_calendar():
    return {"totalContributions": 0, "weeks": [
        {"contributionDays": [{"weekday": d, "contributionCount": (i * 3 + d * 5) % 8
                               if (i + d) % 3 else 0} for d in range(7)]}
        for i in range(53)
    ]}


def render(calendar, preview=False):
    weeks = calendar["weeks"]
    if not weeks or len(weeks) > 54:
        raise ValueError("Unexpected calendar dimensions")
    palette = ["#202e48", "#314b70", "#255e82", "#1a9cbb", "#67e8f9"]
    cells = []
    for col, week in enumerate(weeks):
        for day in week["contributionDays"]:
            row = int(day["weekday"])
            count = int(day["contributionCount"])
            if not 0 <= row <= 6 or count < 0:
                raise ValueError("Invalid calendar entry")
            level = 0 if count == 0 else 1 if count <= 2 else 2 if count <= 5 else 3 if count <= 9 else 4
            x, y = 44 + 19 * col, 59 + 18 * row
            cells.append(f'<rect x="{x}" y="{y}" width="14" height="13" rx="3" fill="{palette[level]}"/>')
    end = 44 + 19 * (len(weeks) - 1) + 7
    path = "M 51 65 " + " ".join(
        f"H {end if row % 2 == 0 else 51}" + (f" V {65 + 18 * (row + 1)}" if row < 6 else "")
        for row in range(7)
    )
    subtitle = ("DESIGN PREVIEW · sample pattern, not your actual activity" if preview
                else f'{int(calendar["totalContributions"]):,} contributions · last year · refreshed {dt.date.today().isoformat()}')
    # A geometric cyan rover is intentionally distinct from the original arcade character.
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="220" viewBox="0 0 1120 220" role="img" aria-label="{html.escape(subtitle)}">
<rect x="1" y="1" width="1118" height="218" rx="16" fill="#0b1326" stroke="#34466a"/>
<text x="44" y="26" fill="#e2e8f0" font-family="monospace" font-weight="bold" font-size="17">CONTRIBUTION MAZE</text>
<text x="44" y="44" fill="#a5b4fc" font-family="monospace" font-size="12">{html.escape(subtitle)}</text>
{''.join(cells)}
<path d="{path}" fill="none" stroke="#a78bfa" stroke-width="1" opacity=".15" stroke-dasharray="3 5"/>
<g>
  <rect x="-7" y="-7" width="14" height="14" rx="4" fill="#a78bfa" stroke="#e2e8f0" stroke-width="1"/>
  <path d="M-3 -3L4 0L-3 3Z" fill="#0b1326"/>
  <animateMotion dur="26s" repeatCount="indefinite" path="{path}"/>
</g>
<text x="44" y="205" font-family="monospace" font-size="12" fill="#a5b4fc">Less activity</text>
{''.join(f'<rect x="{145+i*17}" y="194" width="12" height="12" rx="3" fill="{c}"/>' for i,c in enumerate(palette))}
<text x="236" y="205" font-family="monospace" font-size="12" fill="#a5b4fc">More activity</text>
</svg>
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--login", default="nabil4416")
    args = parser.parse_args()
    svg = render(demo_calendar() if args.preview else fetch(args.login), args.preview)
    ET.fromstring(svg)
    OUT.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
