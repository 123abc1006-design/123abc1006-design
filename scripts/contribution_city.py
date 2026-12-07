"""Render the public GitHub contribution calendar as an isometric SVG."""

import json
import math
import os
import sys
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen


QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
}
"""
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
COLORS = (
    ("#dbe6fb", "#afc1e2", "#c3d0eb"),
    ("#a4baf1", "#6c87ca", "#849de0"),
    ("#879bec", "#5368b6", "#677ed4"),
    ("#7775d1", "#4c49a3", "#5d5ab9"),
    ("#6650b3", "#3d2d79", "#524099"),
)


def fetch_weeks(login, token):
    request = Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Profile-Contribution-City",
        },
    )
    with urlopen(request, timeout=25) as response:
        result = json.load(response)
    if result.get("errors") or not result.get("data", {}).get("user"):
        raise RuntimeError("GitHub did not return a contribution calendar.")
    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def polygon(points, color):
    coordinates = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polygon points="{coordinates}" fill="{color}"/>'


def building(x, y, height, level, label):
    top_color, left_color, right_color = COLORS[level]
    a, b, c, d = (x, y), (x + 11, y + 1.3), (x + 16.7, y - 5.2), (x + 5.7, y - 6.5)
    top = [(px, py - height) for px, py in (a, b, c, d)]
    return (
        f'<g><title>{label}</title>'
        + polygon((top[0], top[1], b, a), left_color)
        + polygon((top[1], top[2], c, b), right_color)
        + polygon(top, top_color)
        + "</g>"
    )


def render(weeks):
    cells = [(week, row) for week, rows in enumerate(weeks) for row in rows["contributionDays"]]
    if not cells:
        raise ValueError("No days were returned by GitHub.")

    greatest_count = max(row["contributionCount"] for _, row in cells) or 1
    first, last = (date.fromisoformat(cells[i][1]["date"]).isoformat() for i in (0, -1))
    buildings = []
    for week, row in cells:
        day = row["weekday"]
        x = 42 + 14 * week + 7 * day
        y = 152 + 1.6 * week - 8 * day
        count = row["contributionCount"]
        level = LEVELS.index(row["contributionLevel"])
        height = 2 if count == 0 else 5 + 47 * math.sqrt(count / greatest_count)
        label = f'{date.fromisoformat(row["date"]).isoformat()} · {count} contributions'
        buildings.append((y, building(x, y, height, level, label)))

    city = "\n".join(svg for _, svg in sorted(buildings, key=lambda item: item[0]))
    legend = "\n".join(
        f'<rect x="{702 + i * 17}" y="255" width="14" height="11" rx="2" fill="{colors[0]}"/>'
        for i, colors in enumerate(COLORS)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 283" width="880" height="283" role="img" aria-labelledby="title desc">
  <title id="title">GitHub contribution city</title>
  <desc id="desc">Daily public contribution counts from {first} to {last} are shown as isometric columns.</desc>
  <rect x="1" y="1" width="878" height="281" rx="17" fill="#eef3ff" stroke="#c6d4ef"/>
  <g font-family="Segoe UI, Arial, sans-serif">
    <text x="30" y="34" font-weight="700" font-size="21" fill="#192e53">Contribution City</text>
    <text x="30" y="55" font-size="12" fill="#455b7e">{first} to {last} · Public GitHub activity</text>
    <text x="661" y="265" font-size="11" fill="#455b7e">Fewer</text>
    <text x="792" y="265" font-size="11" fill="#455b7e">More</text>
  </g>
  {city}
  {legend}
</svg>
'''


if __name__ == "__main__":
    output = Path(sys.argv[1])
    weeks = fetch_weeks(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GITHUB_TOKEN"])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render(weeks), encoding="utf-8")
