#!/usr/bin/env python3
"""Generate a readable, dynamically updated GitHub language donut chart."""

import json
import math
import os
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "DilshadSultana")
TOKEN = os.environ.get("GITHUB_TOKEN")
OUTPUT = Path("assets/most-used-languages.svg")
TOP_N = 5
COLORS = {
    "Python": "#3776AB",
    "Jupyter Notebook": "#DA5B0B",
    "JavaScript": "#F1E05A",
    "HTML": "#E34F26",
    "CSS": "#563D7C",
    "TeX": "#3D6117",
    "MATLAB": "#E16737",
    "C": "#555555",
    "C++": "#F34B7D",
    "Java": "#B07219",
    "Shell": "#89E051",
    "TypeScript": "#3178C6",
    "Fortran": "#4D41B1",
    "R": "#198CE7",
    "Jupyter": "#DA5B0B",
}
FALLBACK = ["#3776AB", "#DA5B0B", "#F1E05A", "#E34F26", "#3D6117"]


def api_get(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "github-profile-language-chart",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def collect_languages():
    totals = defaultdict(int)
    page = 1
    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?type=owner&per_page=100&page={page}"
        )
        repos = api_get(url)
        if not repos:
            break
        for repo in repos:
            if repo.get("fork") or repo.get("archived"):
                continue
            for language, byte_count in api_get(repo["languages_url"]).items():
                totals[language] += byte_count
        if len(repos) < 100:
            break
        page += 1
    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:TOP_N]
    if not ranked:
        raise RuntimeError("GitHub returned no language data; refusing to replace the chart.")
    total_bytes = sum(value for _, value in ranked)
    return [(name, value, value / total_bytes * 100) for name, value in ranked]


def make_svg(languages):
    width, height = 560, 410
    cx, cy, radius, stroke = 280, 166, 88, 30
    circumference = 2 * math.pi * radius
    pieces = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Most Used Languages</title>',
        '<desc id="desc">A dynamically updated donut chart of the five most used programming languages across non-fork, non-archived public repositories.</desc>',
        '<style>text{transition:fill .15s ease}@media(prefers-color-scheme:dark){.chart-title{fill:#c9d1d9}.chart-label{fill:#c9d1d9}.chart-track{stroke:#30363d}}</style>',
        '<text class="chart-title" x="280" y="38" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="22" font-weight="600" fill="#36536d">Most Used Languages</text>',
        f'<circle class="chart-track" cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="#edf0f2" stroke-width="{stroke}"/>',
    ]

    offset = 0.0
    for index, (name, byte_count, percentage) in enumerate(languages):
        segment = circumference * percentage / 100
        color = COLORS.get(name, FALLBACK[index % len(FALLBACK)])
        pieces.append(
            f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" '
            f'stroke="{color}" stroke-width="{stroke}" '
            f'stroke-dasharray="{segment:.3f} {circumference - segment:.3f}" '
            f'stroke-dashoffset="{-offset:.3f}" transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += segment

    # Two-column legend; 16px labels are intentionally readable at profile scale.
    for index, (name, byte_count, percentage) in enumerate(languages):
        column = index % 2
        row = index // 2
        x = 88 + column * 220
        y = 300 + row * 37
        color = COLORS.get(name, FALLBACK[index % len(FALLBACK)])
        label = f"{name}  {percentage:.2f}%"
        pieces.extend([
            f'<circle cx="{x}" cy="{y - 5}" r="6" fill="{color}"/>',
            f'<text x="{x + 15}" y="{y}" font-family="Arial, Helvetica, sans-serif" font-size="16" fill="#52606d" class="chart-label">{escape(label)}</text>',
        ])

    pieces.append("</svg>")
    return "\n".join(pieces) + "\n"


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    svg = make_svg(collect_languages())
    OUTPUT.write_text(svg, encoding="utf-8")
    print(f"Updated {OUTPUT}")


if __name__ == "__main__":
    main()
