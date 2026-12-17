"""Paleta e helpers compartilhados pelos geradores de SVG do perfil."""

from html import escape

BG = "#0a0b10"
PANEL = "#11131b"
PANEL_ALT = "#151826"
BORDER = "#23273a"
TEXT = "#e6e7ee"
MUTED = "#8b90a7"
SOFT = "#c3c6d4"
VIOLET = "#a78bfa"
VIOLET_DARK = "#7c3aed"
CYAN = "#22d3ee"
GREEN = "#4ade80"
GOLD = "#fbbf24"
PINK = "#f472b6"
ORANGE = "#fb923c"

SANS = "'Segoe UI',Inter,Roboto,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','Cascadia Code',Consolas,'DejaVu Sans Mono','Liberation Mono',monospace"

BASE_STYLE = (
    "@keyframes bl{50%{opacity:0}}"
    ".cur{animation:bl 1s steps(1) infinite}"
    "@media (prefers-reduced-motion:reduce){.cur{animation:none}}"
)


def esc(value) -> str:
    return escape(str(value), quote=True)


def svg(width: int, height: int, body: str, title: str, desc: str = "") -> str:
    description = f'<desc id="d">{esc(desc)}</desc>' if desc else ""
    labelled = "t d" if desc else "t"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="{labelled}">\n'
        f'<title id="t">{esc(title)}</title>{description}\n'
        f"<style>{BASE_STYLE}</style>\n{body}\n</svg>\n"
    )


def text(
    x: float,
    y: float,
    value: str,
    size: float = 16,
    fill: str = TEXT,
    font: str = SANS,
    weight: int = 400,
    anchor: str = "start",
    extra: str = "",
) -> str:
    return (
        f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}" {extra}>{esc(value)}</text>'
    )


def chip(x: float, y: float, label: str, color: str = VIOLET, size: float = 11) -> tuple[str, float]:
    width = round(len(label) * size * 0.62 + 22)
    markup = (
        f'<rect x="{x}" y="{y}" width="{width}" height="25" rx="12.5" fill="{color}" '
        f'fill-opacity=".12" stroke="{color}" stroke-opacity=".5"/>'
        + text(x + width / 2, y + 17, label, size, color, MONO, 600, "middle")
    )
    return markup, width


def chips(x: float, y: float, labels: list[str], color: str = VIOLET, gap: float = 8) -> str:
    parts = []
    for label in labels:
        markup, width = chip(x, y, label, color)
        parts.append(markup)
        x += width + gap
    return "".join(parts)


def pulse(cx: float, cy: float, color: str = GREEN, radius: float = 4, duration: float = 1.8) -> str:
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="{color}">'
        f'<animate attributeName="opacity" values="1;.25;1" dur="{duration}s" repeatCount="indefinite"/></circle>'
    )


def key_times(values: list[float]) -> str:
    return ";".join(f"{value:.4f}" for value in values)
