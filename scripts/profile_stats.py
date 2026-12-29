
import json
import html
import re
import os
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
USERNAME = "nabil4416"


def fetch_repositories():
    repos = []
    page = 1

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "GitHub-Profile-Stats"
    }

    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?type=owner&per_page=100&page={page}"
        )
        request = urllib.request.Request(url, headers=headers)

        with urllib.request.urlopen(request, timeout=30) as response:
            batch = json.load(response)

        repos.extend(repo for repo in batch if not repo["fork"])

        if len(batch) < 100:
            break

        page += 1

    return repos


def read_contributions():
    root = ET.parse(ASSETS / "contributions.svg").getroot()
    label = root.attrib.get("aria-label", "")

    match = re.search(r"([\d,]+) contributions", label)

    if not match:
        raise ValueError("No real contribution count found")

    return int(match.group(1).replace(",", ""))


def card(title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg"
        width="520" height="260" viewBox="0 0 520 260">
        <rect x="1" y="1" width="518" height="258"
            rx="16" fill="#0B1326" stroke="#34466A"/>
        <g font-family="monospace">
            <text x="26" y="35" font-size="21"
                font-weight="bold" fill="#67E8F9">
                {html.escape(title)}
            </text>
            {body}
        </g>
    </svg>'''


def activity_card(repos, contributions):
    stars = sum(repo["stargazers_count"] for repo in repos)

    items = [
        ("Contributions (last year)", contributions),
        ("Public non-fork repositories", len(repos)),
        ("Stars on those repositories", stars)
    ]

    body = ""

    for i, (label, value) in enumerate(items):
        y = 85 + i * 58

        body += f'''
        <text x="26" y="{y}" font-size="15" fill="#CBD5E1">
            {label}
        </text>
        <text x="490" y="{y}" font-size="23"
            text-anchor="end" fill="#A78BFA">
            {value:,}
        </text>'''

    return card("GitHub Activity", body)


def languages_card(repos):
    languages = Counter(
        repo["language"] for repo in repos if repo["language"]
    )

    total = sum(languages.values())
    colors = ["#67E8F9", "#A78BFA", "#60A5FA",
              "#FBBF24", "#34D399"]

    body = '''
    <text x="26" y="55" font-size="12" fill="#94A3B8">
        Public non-fork repos by primary language
    </text>
    '''

    for i, (language, count) in enumerate(languages.most_common(5)):
        y = 84 + i * 34
        width = 300 * count / total

        body += f'''
        <text x="26" y="{y}" font-size="14" fill="#E2E8F0">
            {html.escape(language[:19])}
        </text>
        <rect x="175" y="{y - 11}"
            width="300" height="10" rx="5" fill="#26334D"/>
        <rect x="175" y="{y - 11}"
            width="{width:.1f}" height="10"
            rx="5" fill="{colors[i]}"/>
        <text x="490" y="{y}" font-size="12"
            text-anchor="end" fill="#E2E8F0">{count}</text>
        '''

    return card("Top Languages", body)


def main():
    repos = fetch_repositories()
    contributions = read_contributions()

    outputs = {
        "stats.svg": activity_card(repos, contributions),
        "languages.svg": languages_card(repos)
    }

    for name, svg in outputs.items():
        ET.fromstring(svg)
        (ASSETS / name).write_text(svg, encoding="utf-8")
        print(f"Generated: {name}")


if __name__ == "__main__":
    main()
