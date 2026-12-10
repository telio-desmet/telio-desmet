#!/usr/bin/env python3
"""Génère un SVG des langages les plus utilisés depuis les dépôts publics GitHub."""

from __future__ import annotations

import html
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
USERNAME = os.environ.get("GITHUB_USERNAME", "telio-desmet")
LANGS_COUNT = int(os.environ.get("LANGS_COUNT", "8"))
OUTPUT = ROOT / "assets" / "top-languages.svg"

BAR_WIDTH = 240
BAR_X = 150
ROW_HEIGHT = 34
VALUE_X = 402
WIDTH = 520

COLORS = {
    "C": "#555555",
    "C#": "#178600",
    "C++": "#f34b7d",
    "CSS": "#563d7c",
    "Dart": "#00B4AB",
    "Dockerfile": "#384d54",
    "Go": "#00ADD8",
    "HTML": "#e34c26",
    "Java": "#b07219",
    "JavaScript": "#f1e05a",
    "Jupyter Notebook": "#DA5B0B",
    "Makefile": "#427819",
    "PHP": "#4F5D95",
    "Python": "#3572A5",
    "Ruby": "#701516",
    "Rust": "#dea584",
    "Sass": "#a53b70",
    "Shell": "#89e051",
    "Svelte": "#ff3e00",
    "Swift": "#F05138",
    "TeX": "#3D6117",
    "TypeScript": "#3178c6",
    "Vue": "#41b883",
}


def gh_json(args: list[str]) -> object:
    result = subprocess.run(
        ["gh", *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return json.loads(result.stdout)


def language_totals() -> dict[str, int]:
    repos = gh_json(
        [
            "repo",
            "list",
            USERNAME,
            "--visibility",
            "public",
            "--limit",
            "1000",
            "--json",
            "nameWithOwner,isFork,isArchived",
        ]
    )
    assert isinstance(repos, list)

    totals: dict[str, int] = {}
    for repo in repos:
        if not isinstance(repo, dict):
            continue
        if repo.get("isFork") or repo.get("isArchived"):
            continue

        name_with_owner = repo.get("nameWithOwner")
        if not isinstance(name_with_owner, str):
            continue

        languages = gh_json(["api", f"repos/{name_with_owner}/languages"])
        if not isinstance(languages, dict):
            continue

        for language, byte_count in languages.items():
            if isinstance(language, str) and isinstance(byte_count, int):
                totals[language] = totals.get(language, 0) + byte_count

    return totals


def render_svg(totals: dict[str, int]) -> str:
    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:LANGS_COUNT]
    total_bytes = sum(totals.values())
    height = 72 + ROW_HEIGHT * max(len(ranked), 1)

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
            f'viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="title description">'
        ),
        "  <title id=\"title\">Langages les plus utilisés</title>",
        (
            '  <desc id="description">Part des octets de code par langage sur les dépôts '
            "publics non forkés et non archivés.</desc>"
        ),
        """  <style>
    .text { fill: #24292f; }
    .muted { fill: #57606a; }
    .track { fill: #d0d7de; }
    @media (prefers-color-scheme: dark) {
      .text { fill: #f0f6fc; }
      .muted { fill: #8b949e; }
      .track { fill: #30363d; }
    }
  </style>""",
        (
            '  <text class="text" x="0" y="24" font-family="-apple-system, BlinkMacSystemFont, '
            'Segoe UI, sans-serif" font-size="18" font-weight="600">Langages les plus utilisés</text>'
        ),
    ]

    if not ranked:
        parts.append(
            '  <text class="muted" x="0" y="58" font-family="sans-serif" font-size="14">'
            "Aucune donnée de langage pour le moment.</text>"
        )
    else:
        for index, (language, byte_count) in enumerate(ranked):
            percentage = byte_count / total_bytes * 100 if total_bytes else 0
            filled_width = BAR_WIDTH * percentage / 100
            y = 52 + index * ROW_HEIGHT
            label = html.escape(language, quote=True)
            color = COLORS.get(language, "#8b949e")
            if 0 < percentage < 0.05:
                value = "<0,1 %"
            else:
                value = f"{percentage:.1f}".replace(".", ",") + " %"
            label_font_size = 12 if len(language) <= 18 else 11

            parts.extend(
                [
                    (
                        f'  <text class="text" x="0" y="{y + 11}" font-family="-apple-system, '
                        f'BlinkMacSystemFont, Segoe UI, sans-serif" font-size="{label_font_size}">'
                        f"{label}</text>"
                    ),
                    (
                        f'  <rect class="track" x="{BAR_X}" y="{y}" width="{BAR_WIDTH}" '
                        'height="12" rx="6"/>'
                    ),
                    (
                        f'  <rect x="{BAR_X}" y="{y}" width="{filled_width:.2f}" height="12" '
                        f'rx="6" fill="{color}"/>'
                    ),
                    (
                        f'  <text class="muted" x="{VALUE_X}" y="{y + 11}" text-anchor="end" '
                        'font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" '
                        f'font-size="12">{html.escape(value)}</text>'
                    ),
                ]
            )

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    totals = language_totals()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_svg(totals), encoding="utf-8")
    print(f"SVG généré : {OUTPUT}")


if __name__ == "__main__":
    main()
