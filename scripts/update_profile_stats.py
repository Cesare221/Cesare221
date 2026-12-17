#!/usr/bin/env python3
"""Gera os cards animados de atividade pública do perfil.

Fontes de dados:
- repositórios e linguagens: API REST do GitHub (somente repositórios públicos próprios, sem forks);
- calendário de contribuições: GraphQL quando GH_TOKEN existe; sem token, o fragmento público
  do próprio perfil (útil para testar localmente).
"""

import json
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

PROFILE_DIR = Path(__file__).resolve().parents[1] / "profile"
sys.path.insert(0, str(PROFILE_DIR))

from theme import (  # noqa: E402
    BORDER,
    CYAN,
    GREEN,
    MONO,
    MUTED,
    PANEL,
    PINK,
    SANS,
    TEXT,
    VIOLET,
    svg,
    text,
)

USERNAME = os.environ.get("GH_USER", "Cesare221")
API_ROOT = "https://api.github.com"
IGNORED_LANGUAGES = {
    "HTML", "CSS", "SCSS", "Less", "Dockerfile", "Shell", "Batchfile", "PowerShell", "Makefile",
    "Procfile", "Jupyter Notebook", "PLpgSQL", "TSQL", "Mako",
}
LANGUAGE_COLORS = {
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#3572A5", "C#": "#178600",
    "C": "#a8b9cc", "C++": "#f34b7d", "Java": "#b07219", "Go": "#00ADD8",
}
FALLBACK_COLORS = ["#a78bfa", "#22d3ee", "#4ade80", "#f472b6", "#fb923c", "#fbbf24"]
LEVELS = ["#1b1f2e", "#3b2a6b", "#5b3fb0", "#8b6cf0", "#c4b5fd"]
MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

CALENDAR_QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


# ------------------------------------------------------------------ coleta
def request_json(url: str, token: str | None, payload: dict | None = None) -> Any:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "Cesare221-profile-stats"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    try:
        with urlopen(Request(url, data=data, headers=headers), timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"GitHub API respondeu HTTP {error.code} para {url}") from error
    except URLError as error:
        raise RuntimeError(f"Não foi possível acessar {url}: {error.reason}") from error
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Resposta JSON inválida em {url}") from error


def collect_repositories(token: str | None) -> list[str]:
    names: list[str] = []
    page = 1
    while True:
        url = f"{API_ROOT}/users/{quote(USERNAME)}/repos?type=owner&per_page=100&page={page}"
        response = request_json(url, token)
        if not isinstance(response, list):
            raise RuntimeError("A GitHub API retornou uma lista de repositórios inválida.")
        for repository in response:
            owner = repository.get("owner") if isinstance(repository, dict) else None
            login = owner.get("login") if isinstance(owner, dict) else None
            if not isinstance(login, str) or login.casefold() != USERNAME.casefold():
                continue
            if repository.get("private") is not False or repository.get("fork") is True:
                continue
            if not isinstance(repository.get("name"), str):
                raise RuntimeError("A GitHub API retornou um repositório sem nome.")
            names.append(repository["name"])
        if len(response) < 100:
            return names
        page += 1


def collect_languages(names: list[str], token: str | None) -> list[tuple[str, float]]:
    """Cada repositório pesa igual, para que um projeto grande não domine o gráfico."""
    shares: dict[str, float] = {}
    for name in names:
        response = request_json(f"{API_ROOT}/repos/{quote(USERNAME)}/{quote(name, safe='')}/languages", token)
        if not isinstance(response, dict):
            raise RuntimeError(f"Linguagens inválidas para o repositório {name}.")
        sizes = {}
        for language, size in response.items():
            if not isinstance(language, str) or type(size) is not int or size < 0:
                raise RuntimeError(f"Dados de linguagem inválidos para o repositório {name}.")
            if language not in IGNORED_LANGUAGES:
                sizes[language] = size
        total = sum(sizes.values())
        for language, size in sizes.items():
            shares[language] = shares.get(language, 0) + size / total
    overall = sum(shares.values()) or 1
    ranked = sorted(shares.items(), key=lambda item: (-item[1], item[0]))
    return [(language, share * 100 / overall) for language, share in ranked]


def group_weeks(days: dict[str, int]) -> list[list[tuple[str, int]]]:
    weeks: dict[date, list[tuple[str, int]]] = {}
    for iso in sorted(days):
        current = date.fromisoformat(iso)
        sunday = current - timedelta(days=(current.weekday() + 1) % 7)
        weeks.setdefault(sunday, []).append((iso, days[iso]))
    return [weeks[key] for key in sorted(weeks)]


def calendar_from_graphql(response: dict) -> list[list[tuple[str, int]]]:
    if response.get("errors"):
        raise RuntimeError(f"GraphQL retornou erros: {response['errors']}")
    try:
        weeks = response["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        days = {day["date"]: int(day["contributionCount"]) for week in weeks for day in week["contributionDays"]}
    except (KeyError, TypeError, ValueError) as error:
        raise RuntimeError("Resposta GraphQL de contribuições em formato inesperado.") from error
    if not days:
        raise RuntimeError("O calendário de contribuições veio vazio.")
    return group_weeks(days)


def calendar_from_fragment(markup: str) -> list[list[tuple[str, int]]]:
    tips = {
        match.group(1): re.match(r"(\d+)\s+contribution", match.group(2).strip())
        for match in re.finditer(r'<tool-tip\b[^>]*?\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', markup)
    }
    days: dict[str, int] = {}
    for tag in re.findall(r"<td\b[^>]*>", markup):
        iso = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        identifier = re.search(r'\bid="([^"]+)"', tag)
        if iso and identifier:
            found = tips.get(identifier.group(1))
            days[iso.group(1)] = int(found.group(1)) if found else 0
    if not days:
        raise RuntimeError("Não encontrei o calendário público de contribuições.")
    return group_weeks(days)


def collect_calendar(token: str | None) -> list[list[tuple[str, int]]]:
    if token:
        return calendar_from_graphql(request_json(f"{API_ROOT}/graphql", token, {
            "query": CALENDAR_QUERY, "variables": {"login": USERNAME}}))
    request = Request(f"https://github.com/users/{quote(USERNAME)}/contributions",
                      headers={"User-Agent": "Cesare221-profile-stats"})
    try:
        with urlopen(request, timeout=30) as response:
            return calendar_from_fragment(response.read().decode("utf-8"))
    except (HTTPError, URLError) as error:
        raise RuntimeError(f"Não foi possível ler o calendário público: {error}") from error


def summarize(calendar: list[list[tuple[str, int]]]) -> dict[str, int]:
    counts = [count for week in calendar for _, count in week]
    best = current = 0
    for count in counts:
        current = current + 1 if count else 0
        best = max(best, current)
    return {"total": sum(counts), "active": sum(1 for count in counts if count), "streak": best}


def collect(token: str | None) -> dict[str, Any]:
    names = collect_repositories(token)
    return {
        "repos": len(names),
        "languages": collect_languages(names, token),
        "calendar": collect_calendar(token),
    }


# ------------------------------------------------------------------ desenho
def fmt(number: int) -> str:
    return f"{number:,}".replace(",", ".")


def shine(width: float, height: float, name: str, x: float = 0, y: float = 0, radius: float = 8,
          duration: float = 8, opacity: float = 0.10) -> str:
    return (
        f'<defs><clipPath id="{name}-clip"><rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}"/></clipPath>'
        f'<linearGradient id="{name}-band" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="#fff" stop-opacity="{opacity}"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
        f'<g clip-path="url(#{name}-clip)"><rect x="{x - 90}" y="{y}" width="90" height="{height}" fill="url(#{name}-band)">'
        f'<animate attributeName="x" values="{x - 90};{x + width};{x + width}" keyTimes="0;.5;1" dur="{duration}s" repeatCount="indefinite"/></rect></g>'
    )


def stats_card(data: dict[str, Any]) -> str:
    summary = summarize(data["calendar"])
    width, height = 880, 170
    tiles = [
        (fmt(summary["total"]), "CONTRIBUIÇÕES", "no último ano", VIOLET),
        (fmt(summary["active"]), "DIAS ATIVOS", "com ao menos uma", CYAN),
        (fmt(summary["streak"]), "MAIOR SEQUÊNCIA", "dias seguidos", GREEN),
        (fmt(data["repos"]), "REPOSITÓRIOS", "públicos, sem forks", PINK),
    ]
    tile_width, gap = 205, 20
    body = []
    for index, (value, label, caption, color) in enumerate(tiles):
        x = index * (tile_width + gap)
        body.append(
            f'<rect x="{x + .5}" y=".5" width="{tile_width - 1}" height="{height - 1}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>'
            f'<rect x="{x + 20}" y="22" width="26" height="4" rx="2" fill="{color}"><animate attributeName="width" values="26;54;26" dur="4s" begin="{index * .5}s" repeatCount="indefinite"/></rect>'
            + text(x + 20, 92, value, 46, TEXT, SANS, 800, "start", 'letter-spacing="-1"')
            + text(x + 20, 124, label, 11.5, color, MONO, 700, "start", 'letter-spacing="2"')
            + text(x + 20, 146, caption, 12.5, MUTED, MONO)
            + shine(tile_width, height, f"tile{index}", x, 0, 12, 9 + index, 0.06)
        )
    return svg(width, height, "\n".join(body), "Resumo da atividade pública no GitHub",
               "; ".join(f"{value} {label.lower()}" for value, label, _, _ in tiles))


def languages_card(data: dict[str, Any], limit: int = 6) -> str:
    width = 880
    ranked = [item for item in data["languages"] if item[1] >= 1][:limit]
    rest = 100 - sum(share for _, share in ranked)
    items = [(name, LANGUAGE_COLORS.get(name, FALLBACK_COLORS[index % len(FALLBACK_COLORS)]), share)
             for index, (name, share) in enumerate(ranked)]
    if rest > 0.5:
        items.append(("Outras", "#3b4058", rest))
    height = 100 + ((len(items) - 1) // 4) * 30 + 26
    inner = width - 48
    body = [
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>',
        text(24, 38, "LINGUAGENS MAIS USADAS", 11.5, VIOLET, MONO, 700, "start", 'letter-spacing="2"'),
        text(width - 24, 38, "média entre repositórios públicos · sem HTML, CSS e scripts", 11.5, MUTED, MONO, 400, "end"),
        f'<clipPath id="bar"><rect x="24" y="54" width="{inner}" height="12" rx="6"/></clipPath>',
        f'<rect x="24" y="54" width="{inner}" height="12" rx="6" fill="#1b1f2e"/>',
    ]
    cursor = 24.0
    segments = []
    for name, color, share in items:
        segment = inner * share / 100
        segments.append(f'<rect x="{cursor:.1f}" y="54" width="{segment:.1f}" height="12" fill="{color}"/>')
        cursor += segment
    body.append(f'<g clip-path="url(#bar)">{"".join(segments)}</g>')
    body.append(shine(inner, 12, "bar", 24, 54, 6, 6, 0.35))
    columns = 4
    for index, (name, color, share) in enumerate(items):
        x = 24 + (index % columns) * (inner / columns)
        y = 100 + (index // columns) * 30
        body.append(
            f'<circle cx="{x + 5:.1f}" cy="{y - 5}" r="5" fill="{color}"/>'
            + text(x + 18, y, name, 14, TEXT, SANS, 600)
            + text(x + inner / columns - 28, y, f"{share:.1f}%".replace(".", ","), 12.5, MUTED, MONO, 400, "end")
        )
    return svg(width, height, "\n".join(body), "Linguagens mais usadas nos repositórios públicos",
               ", ".join(f"{name} {share:.1f}%" for name, _, share in items))


def level_for(count: int, maximum: int, curve: float = 1.0) -> int:
    if count == 0:
        return 0
    ratio = (count / maximum) ** curve
    return 1 if ratio <= .15 else 2 if ratio <= .35 else 3 if ratio <= .65 else 4


def weekday_index(iso: str) -> int:
    return (date.fromisoformat(iso).weekday() + 1) % 7


def heatmap_card(data: dict[str, Any]) -> str:
    calendar = data["calendar"][-53:]
    summary = summarize(calendar)
    width, height = 880, 200
    cell, gap, x0, y0 = 12, 3, 52, 66
    maximum = max([count for week in calendar for _, count in week] + [1])
    body = [
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>',
        text(24, 38, "CONTRIBUIÇÕES NO ÚLTIMO ANO", 11.5, VIOLET, MONO, 700, "start", 'letter-spacing="2"'),
        f'<text x="{width - 24}" y="38" text-anchor="end" font-family="{MONO}" font-size="12.5">'
        f'<tspan fill="{TEXT}" font-weight="700">{fmt(summary["total"])}</tspan><tspan fill="{MUTED}"> contribuições</tspan></text>',
    ]
    last_month = None
    for week_index, week in enumerate(calendar):
        x = x0 + week_index * (cell + gap)
        month = int(week[0][0][5:7])
        if month != last_month and week_index < len(calendar) - 2:
            body.append(text(x, y0 - 10, MONTHS[month - 1], 11, MUTED, MONO))
            last_month = month
        for iso, count in week:
            body.append(f'<rect x="{x}" y="{y0 + weekday_index(iso) * (cell + gap)}" width="{cell}" height="{cell}" rx="3" '
                        f'fill="{LEVELS[level_for(count, maximum)]}"/>')
    for index, label in [(1, "seg"), (3, "qua"), (5, "sex")]:
        body.append(text(x0 - 10, y0 + index * (cell + gap) + 10, label, 10.5, MUTED, MONO, 400, "end"))
    grid_width = len(calendar) * (cell + gap)
    body.append(shine(grid_width, 7 * (cell + gap), "heat", x0, y0, 4, 7, 0.12))
    legend = width - 24 - 5 * 15 - 40
    body.append(text(legend - 8, height - 14, "menos", 10.5, MUTED, MONO, 400, "end"))
    body.extend(f'<rect x="{legend + i * 15}" y="{height - 24}" width="11" height="11" rx="3" fill="{color}"/>'
                for i, color in enumerate(LEVELS))
    body.append(text(legend + 5 * 15 + 4, height - 14, "mais", 10.5, MUTED, MONO))
    return svg(width, height, "\n".join(body), f"{summary['total']} contribuições no último ano")


def shade(color: str, factor: float) -> str:
    red, green, blue = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(channel * factor))) for channel in (red, green, blue))


def heatmap_3d_card(data: dict[str, Any]) -> str:
    """Mesmo calendário em projeção axonométrica; a altura cresce com a raiz das contribuições do dia."""
    calendar = data["calendar"][-53:]
    summary = summarize(calendar)
    width, height = 880, 350
    maximum = max([count for week in calendar for _, count in week] + [1])
    week_x, week_y, day_x, day_y = 13.4, 2.2, -8.0, 7.0
    max_z, block, origin_x, origin_y = 90, 0.78, 92, 150
    cycle = 14.0

    def project(week: float, day: float, z: float = 0.0) -> tuple[float, float]:
        return origin_x + week * week_x + day * day_x, origin_y + week * week_y + day * day_y - z

    def points(*coords: tuple[float, float]) -> str:
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)

    def faces(week: int, day: int, z: float) -> tuple[str, str, str]:
        top = points(project(week, day, z), project(week + block, day, z), project(week + block, day + block, z), project(week, day + block, z))
        front = points(project(week, day + block), project(week + block, day + block), project(week + block, day + block, z), project(week, day + block, z))
        side = points(project(week + block, day), project(week + block, day + block), project(week + block, day + block, z), project(week + block, day, z))
        return top, front, side

    body = [
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>',
        text(24, 38, "CONTRIBUIÇÕES NO ÚLTIMO ANO · 3D", 11.5, VIOLET, MONO, 700, "start", 'letter-spacing="2"'),
        f'<text x="{width - 24}" y="38" text-anchor="end" font-family="{MONO}" font-size="12.5">'
        f'<tspan fill="{TEXT}" font-weight="700">{fmt(summary["total"])}</tspan><tspan fill="{MUTED}"> contribuições</tspan></text>',
        f'<polygon points="{points(project(-.3, -.3), project(len(calendar) + .1, -.3), project(len(calendar) + .1, 7.1), project(-.3, 7.1))}" fill="#0d0f16" stroke="{BORDER}"/>',
    ]
    cells = sorted(
        (week_index + weekday_index(iso), week_index, weekday_index(iso), count)
        for week_index, week in enumerate(calendar) for iso, count in week
    )
    for _, week_index, day, count in cells:
        color = LEVELS[level_for(count, maximum, 0.5)]
        z = 2.0 if count == 0 else 4 + max_z * (count / maximum) ** 0.5
        full = faces(week_index, day, z)
        fills = (color, shade(color, .62), shade(color, .42))
        if count == 0:
            body.append("<g>" + "".join(f'<polygon points="{p}" fill="{f}"/>' for p, f in zip(full, fills)) + "</g>")
            continue
        flat = faces(week_index, day, 2.0)
        start = (0.3 + week_index * 0.07) / cycle
        end = start + 0.8 / cycle
        animations = "".join(
            f'<polygon points="{f_pts}" fill="{fill}"><animate attributeName="points" dur="{cycle}s" repeatCount="indefinite" '
            f'calcMode="spline" keyTimes="0;{start:.4f};{end:.4f};1" keySplines="0 0 1 1;.2 .8 .3 1;0 0 1 1" '
            f'values="{flat_pts};{flat_pts};{f_pts};{f_pts}"/></polygon>'
            for f_pts, flat_pts, fill in zip(full, flat, fills)
        )
        body.append(f"<g>{animations}</g>")
    last_month = None
    for week_index, week in enumerate(calendar):
        month = int(week[0][0][5:7])
        if month != last_month and week_index < len(calendar) - 2:
            x, y = project(week_index, 7.9)
            body.append(text(round(x, 1), round(y + 4, 1), MONTHS[month - 1], 11, MUTED, MONO))
            last_month = month
    for index, label in [(1, "seg"), (3, "qua"), (5, "sex")]:
        x, y = project(-.7, index + .5)
        body.append(text(round(x, 1), round(y + 4, 1), label, 10.5, MUTED, MONO, 400, "end"))
    info = [(fmt(summary["active"]), "dias ativos", CYAN), (f"{summary['streak']} dias", "maior sequência", GREEN)]
    for index, (value, label, color) in enumerate(info):
        x = 24 + index * 150
        body.append(f'<rect x="{x}" y="58" width="18" height="3" rx="1.5" fill="{color}"/>'
                    + text(x, 86, value, 20, TEXT, SANS, 800) + text(x, 103, label, 10.5, MUTED, MONO))
    legend = width - 24 - 5 * 15 - 30
    body.append(text(legend - 8, 86, "menos", 10.5, MUTED, MONO, 400, "end"))
    for index, color in enumerate(LEVELS):
        bar = 3 + index * 3
        body.append(f'<rect x="{legend + index * 15}" y="{87 - bar}" width="11" height="{bar}" rx="1.5" fill="{color}"/>')
    body.append(text(legend + 5 * 15 + 4, 86, "mais", 10.5, MUTED, MONO))
    body.append(text(width - 24, 103, "altura = contribuições do dia", 10.5, MUTED, MONO, 400, "end"))
    return svg(width, height, "\n".join(body), f"{summary['total']} contribuições no último ano, em 3D")


def render(data: dict[str, Any]) -> dict[str, str]:
    return {
        "stats.svg": stats_card(data),
        "langs.svg": languages_card(data),
        "heatmap.svg": heatmap_card(data),
        "heatmap-3d.svg": heatmap_3d_card(data),
    }


def main() -> None:
    token = os.environ.get("GH_TOKEN") or None
    rendered = render(collect(token))
    for name, content in rendered.items():
        temporary = PROFILE_DIR / f"{name}.tmp"
        temporary.write_text(content, encoding="utf-8")
        temporary.replace(PROFILE_DIR / name)
        print(f"Atualizado profile/{name}")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        sys.exit(f"Erro: {error}")
