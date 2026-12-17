#!/usr/bin/env python3
"""Gera os SVGs animados de apresentação do perfil.

Uso: python profile/gen_assets.py  (escreve os arquivos dentro de profile/)
"""

from pathlib import Path

from theme import (
    BG,
    BORDER,
    CYAN,
    GREEN,
    MONO,
    MUTED,
    ORANGE,
    PANEL,
    PANEL_ALT,
    PINK,
    SANS,
    SOFT,
    TEXT,
    VIOLET,
    VIOLET_DARK,
    chips,
    esc,
    key_times,
    pulse,
    svg,
    text,
)

OUT = Path(__file__).parent
STALE = ("title-education.svg", "title-other-projects.svg")


def save(name: str, content: str) -> None:
    (OUT / name).write_text(content, encoding="utf-8")


def wrap(value: str, limit: int) -> list[str]:
    lines, current = [], ""
    for word in value.split():
        if current and len(current) + len(word) + 1 > limit:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return lines


def shimmer(width: int, height: int, name: str, radius: int, duration: float = 9, opacity: float = 0.07) -> str:
    """Faixa de luz que atravessa o cartão em loop."""
    return (
        f'<defs><clipPath id="{name}-clip"><rect width="{width}" height="{height}" rx="{radius}"/></clipPath>'
        f'<linearGradient id="{name}-band" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="#fff" stop-opacity="{opacity}"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        f"</linearGradient></defs>"
        f'<g clip-path="url(#{name}-clip)"><rect x="-220" y="0" width="220" height="{height}" fill="url(#{name}-band)">'
        f'<animate attributeName="x" values="-220;{width};{width}" keyTimes="0;.45;1" dur="{duration}s" repeatCount="indefinite"/>'
        f"</rect></g>"
    )


def typing_clip(clip_id: str, index: int, count: int, width: float, x: float, y: float, height: float,
                slot: float = 3.6, type_time: float = 1.4) -> str:
    total = slot * count
    start = index * slot
    points = [(0.0, 0.0)]
    if start > 0:
        points.append((start / total, 0.0))
    points += [
        ((start + type_time) / total, width),
        ((start + slot - 0.4) / total, width),
        ((start + slot) / total, 0.0),
    ]
    if points[-1][0] < 1.0:
        points.append((1.0, 0.0))
    return (
        f'<clipPath id="{clip_id}"><rect x="{x}" y="{y}" height="{height}" width="0">'
        f'<animate attributeName="width" dur="{total}s" repeatCount="indefinite" calcMode="linear" '
        f'keyTimes="{key_times([p[0] for p in points])}" values="{";".join(str(round(p[1], 1)) for p in points)}"/>'
        f"</rect></clipPath>"
    )


# ------------------------------------------------------------------ cabeçalho
def header() -> None:
    width, height = 1200, 360
    phrases = [
        "criando SaaS para clínicas e consultórios",
        "construindo APIs com C#/.NET e Node.js",
        "desenvolvendo interfaces com Angular",
        "testando com Playwright e Vitest",
    ]
    char_width = 11.5
    clips, typed = [], []
    for index, phrase in enumerate(phrases):
        clips.append(typing_clip(f"ty{index}", index, len(phrases), len(phrase) * char_width + 6, 96, 286, 34))
        typed.append(f'<g clip-path="url(#ty{index})">{text(96, 310, phrase, 19, TEXT, MONO)}</g>')

    code = [
        ("const", " cesar", " = {", None),
        ("  formacao", ": ", '"Engenharia de Software"', ","),
        ("  transicao", ": ", '"saúde para tecnologia"', ","),
        ("  foco", ": ", '["frontend", "backend", "dados"]', ","),
        ("  qualidade", ": ", '["Playwright", "Vitest"]', ","),
        ("  objetivo", ": ", '"primeira vaga dev"', ","),
        ("}", "", "", None),
    ]
    lines = []
    for index, (key, sep, value, end) in enumerate(code):
        y = 134 + index * 25
        delay = 0.7 + index * 0.22
        if index == 0:
            spans = (f'<tspan fill="{PINK}">const</tspan><tspan fill="{TEXT}"> cesar</tspan>'
                     f'<tspan fill="{MUTED}"> = {{</tspan>')
        elif key == "}":
            spans = f'<tspan fill="{MUTED}">}}</tspan>'
        else:
            spans = (f'<tspan fill="{CYAN}">{esc(key)}</tspan><tspan fill="{MUTED}">{esc(sep)}</tspan>'
                     f'<tspan fill="{GREEN}">{esc(value)}</tspan><tspan fill="{MUTED}">{esc(end or "")}</tspan>')
        lines.append(
            f'<text x="748" y="{y}" font-family="{MONO}" font-size="13.5" opacity="0" xml:space="preserve">{spans}'
            f'<animate attributeName="opacity" from="0" to="1" dur=".35s" begin="{delay:.2f}s" fill="freeze"/></text>'
            + text(728, y, str(index + 1), 12, "#4a4f68", MONO, 400, "end")
        )

    body = f"""
<defs>
  <pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="{VIOLET}" fill-opacity=".10"/></pattern>
  <radialGradient id="g1" cx=".16" cy=".2" r=".55"><stop offset="0" stop-color="{VIOLET_DARK}" stop-opacity=".30"/><stop offset="1" stop-color="{VIOLET_DARK}" stop-opacity="0"/></radialGradient>
  <radialGradient id="g2" cx=".85" cy=".9" r=".5"><stop offset="0" stop-color="{CYAN}" stop-opacity=".16"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>
  <clipPath id="reveal"><rect x="0" y="0" width="0" height="{height}"><animate attributeName="width" from="0" to="680" dur="1.2s" begin=".15s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".2 .7 .2 1"/></rect></clipPath>
  {''.join(clips)}
</defs>
<rect width="{width}" height="{height}" rx="14" fill="{BG}"/>
<rect width="{width}" height="{height}" rx="14" fill="url(#dots)"/>
<rect width="{width}" height="{height}" rx="14" fill="url(#g1)"/>
<rect width="{width}" height="{height}" rx="14" fill="url(#g2)"/>
<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="13.5" fill="none" stroke="{BORDER}"/>
{pulse(66, 52)}
{text(80, 57, "~/Cesare221  ·  online  ·  Engenharia de Software", 12.5, MUTED, MONO, 400, "start", 'letter-spacing="1.2"')}
<g clip-path="url(#reveal)">
  <text x="56" y="160" font-family="{SANS}" font-size="92" font-weight="800" letter-spacing="-4"><tspan fill="#ffffff">C</tspan><tspan fill="{VIOLET}">D</tspan></text>
  {text(62, 214, "Cesar Delmondes", 52, "#ffffff", SANS, 800, "start", 'letter-spacing="-1"')}
</g>
<rect x="64" y="228" width="0" height="4" rx="2" fill="{VIOLET}"><animate attributeName="width" from="0" to="120" dur=".9s" begin=".9s" fill="freeze"/></rect>
<rect x="190" y="228" width="0" height="4" rx="2" fill="{CYAN}"><animate attributeName="width" from="0" to="36" dur=".6s" begin="1.3s" fill="freeze"/></rect>
{text(64, 262, "FULL STACK DEVELOPER  /  ENGENHARIA DE SOFTWARE", 14, VIOLET, MONO, 600, "start", 'letter-spacing="2.2"')}
{text(64, 310, "›", 22, GREEN, MONO, 700)}
{''.join(typed)}
{text(64, 342, "ANGULAR · .NET · NODE.JS · POSTGRESQL · MONGODB · DOCKER", 12, MUTED, MONO, 400, "start", 'letter-spacing="2"')}
<g>
  <rect x="694" y="70" width="456" height="230" rx="12" fill="{PANEL}" stroke="{BORDER}"/>
  <path d="M694 82a12 12 0 0 1 12-12h432a12 12 0 0 1 12 12v18H694z" fill="{PANEL_ALT}"/>
  <circle cx="714" cy="86" r="5.5" fill="#ff5f57"/><circle cx="732" cy="86" r="5.5" fill="#febc2e"/><circle cx="750" cy="86" r="5.5" fill="#28c840"/>
  {text(922, 90, "cesar.ts", 12, MUTED, MONO, 400, "middle")}
  {''.join(lines)}
  <g opacity="0"><animate attributeName="opacity" from="0" to="1" dur=".1s" begin="2.4s" fill="freeze"/>
    <rect x="760" y="{134 + 6 * 25 - 13}" width="9" height="16" fill="{VIOLET}" class="cur"/></g>
</g>
"""
    save("header.svg", svg(width, height, body,
                           "Cesar Delmondes, Full Stack Developer e estudante de Engenharia de Software",
                           "Marca CD com C branca e D violeta, nome, título e frases animadas sobre os projetos e tecnologias."))


# ------------------------------------------------------------------ títulos
def title(slug: str, command: str, tag: str, color: str = VIOLET) -> None:
    width, height = 880, 50
    prompt = "cesar@github:~$ "
    char = 9.0
    start = 24
    prompt_width = len(prompt) * char
    full_width = (len(prompt) + len(command)) * char + 6
    keys = key_times([0, 0.09, 0.93, 1])
    widths = f"{prompt_width + 2};{full_width};{full_width};{prompt_width + 2}"
    cursor_x = f"{start + prompt_width + 4};{start + full_width + 4};{start + full_width + 4};{start + prompt_width + 4}"
    body = f"""
<defs><clipPath id="line"><rect x="{start}" y="0" height="{height}" width="{prompt_width + 2}">
  <animate attributeName="width" dur="11s" repeatCount="indefinite" keyTimes="{keys}" values="{widths}"/></rect></clipPath></defs>
<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="10" fill="{PANEL}" stroke="{BORDER}"/>
<rect x="0" y="12" width="4" height="26" rx="2" fill="{color}"/>
<g clip-path="url(#line)"><text x="{start}" y="31" font-family="{MONO}" font-size="15" xml:space="preserve"><tspan fill="{GREEN}">cesar@github</tspan><tspan fill="{MUTED}">:</tspan><tspan fill="{CYAN}">~</tspan><tspan fill="{MUTED}">$ </tspan><tspan fill="{TEXT}" font-weight="700">{esc(command)}</tspan></text></g>
<rect class="cur" x="{start + prompt_width + 4}" y="17" width="9" height="17" fill="{color}">
  <animate attributeName="x" dur="11s" repeatCount="indefinite" keyTimes="{keys}" values="{cursor_x}"/></rect>
{text(width - 22, 30, tag.upper(), 11, MUTED, MONO, 600, "end", 'letter-spacing="2"')}
"""
    save(f"title-{slug}.svg", svg(width, height, body, f"{tag}: {command}"))


# ------------------------------------------------------------------ sobre
def about() -> None:
    width = 880
    paragraph = wrap(
        "Estudante de Engenharia de Software, construo aplicações completas que conectam interface, regras de negócio, "
        "APIs, dados e deploy. Vim da área da saúde: a experiência em ambientes críticos trouxe responsabilidade e "
        "atenção a processos.",
        88,
    )
    divider = 52 + len(paragraph) * 28 + 4
    height = divider + 40 + 3 * 32 + 26
    rows = [
        ("FORMAÇÃO", "Engenharia de Software · em andamento", CYAN),
        ("TRANSIÇÃO", "Da área da saúde para o desenvolvimento de software", PINK),
        ("FOCO", "Full Stack: Angular, .NET, Node.js e NestJS", VIOLET),
        ("OBJETIVO", "Primeira oportunidade profissional como desenvolvedor", GREEN),
    ]
    body = [
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>',
        shimmer(width, height, "about", 12, 8),
        f'<defs><linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{VIOLET}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{VIOLET}" stop-opacity=".10"/></linearGradient>'
        f'<clipPath id="about-frame"><rect width="{width}" height="{height}" rx="12"/></clipPath></defs>',
        f'<g clip-path="url(#about-frame)"><rect x="0" y="-80" width="{width}" height="80" fill="url(#scan)">'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;0 {height + 80}" dur="7s" repeatCount="indefinite"/></rect></g>',
    ]
    for index, line in enumerate(paragraph):
        body.append(text(36, 52 + index * 28, line, 17, TEXT))
    divider_y = divider
    body.append(f'<line x1="36" y1="{divider_y}" x2="{width - 36}" y2="{divider_y}" stroke="{BORDER}"/>')
    body.append(
        f'<rect x="36" y="{divider_y - 2}" width="56" height="4" rx="2" fill="{VIOLET}">'
        f'<animate attributeName="x" values="36;{width - 92};36" dur="6s" repeatCount="indefinite" calcMode="spline" '
        f'keyTimes="0;.5;1" keySplines=".4 0 .2 1;.4 0 .2 1"/></rect>'
    )
    for index, (label, value, color) in enumerate(rows):
        y = divider + 40 + index * 32
        body.append(
            f'<rect x="38" y="{y - 12}" width="8" height="8" fill="{color}" transform="rotate(45 42 {y - 8})"/>'
            + text(62, y - 1, label, 12, color, MONO, 700, "start", 'letter-spacing="2"')
            + text(204, y, value, 16, TEXT)
        )
    save("about-card.svg", svg(width, height, "\n".join(body), "Sobre Cesar Delmondes",
                               "Estudante de Engenharia de Software em transição da saúde para tecnologia, com foco Full Stack."))


# ------------------------------------------------------------------ projetos
def diagram(color: str, nodes: list[tuple[str, str]], branches: list[tuple[int, str, str]]) -> str:
    x0, y0, node_w, node_h, gap = 548, 84, 80, 50, 34
    parts = [f'<defs><marker id="arrow-{color[1:]}" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
             f'<path d="M0 0L8 4L0 8z" fill="{color}"/></marker></defs>']
    centers = []
    for index, (name, sub) in enumerate(nodes):
        x = x0 + index * (node_w + gap)
        centers.append(x + node_w / 2)
        parts.append(
            f'<rect x="{x}" y="{y0}" width="{node_w}" height="{node_h}" rx="10" fill="{PANEL_ALT}" stroke="{color}" stroke-opacity=".55"/>'
            + text(x + node_w / 2, y0 + 22, name, 13, TEXT, SANS, 700, "middle")
            + text(x + node_w / 2, y0 + 39, sub, 10, MUTED, MONO, 400, "middle")
        )
        if index:
            sx, ex, y = x - gap + 2, x - 6, y0 + node_h / 2
            parts.append(
                f'<line x1="{sx}" y1="{y}" x2="{ex}" y2="{y}" stroke="{color}" stroke-width="1.6" stroke-dasharray="4 4" marker-end="url(#arrow-{color[1:]})">'
                f'<animate attributeName="stroke-dashoffset" from="16" to="0" dur=".9s" repeatCount="indefinite"/></line>'
                f'<circle r="3" fill="{color}"><animateMotion path="M{sx} {y} L{ex} {y}" dur="1.8s" begin="{index * 0.45:.2f}s" repeatCount="indefinite"/></circle>'
            )
    for index, name, sub in branches:
        cx = centers[index]
        top, bottom = y0 + node_h, y0 + node_h + 40
        parts.append(
            f'<line x1="{cx}" y1="{top + 2}" x2="{cx}" y2="{bottom - 6}" stroke="{color}" stroke-width="1.6" stroke-dasharray="4 4" marker-end="url(#arrow-{color[1:]})">'
            f'<animate attributeName="stroke-dashoffset" from="16" to="0" dur=".9s" repeatCount="indefinite"/></line>'
            f'<rect x="{cx - 44}" y="{bottom}" width="88" height="38" rx="10" fill="{PANEL_ALT}" stroke="{color}" stroke-opacity=".35" stroke-dasharray="3 3"/>'
            + text(cx, bottom + 17, name, 12, TEXT, SANS, 700, "middle")
            + text(cx, bottom + 30, sub, 9.5, MUTED, MONO, 400, "middle")
        )
    return "".join(parts)


def project(slug: str, kicker: str, name: str, desc: str, detail: str, stack: list[str], color: str,
            status: str, status_color: str, nodes: list[tuple[str, str]], branches: list[tuple[int, str, str]]) -> None:
    width, height = 880, 262
    status_width = len(status) * 7.2 + 34
    body = [
        f'<defs><radialGradient id="glow" cx="1" cy="0" r=".9"><stop offset="0" stop-color="{color}" stop-opacity=".14"/>'
        f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="sweep" x1="0" x2="1"><stop offset="0" stop-color="{color}" stop-opacity="0"/><stop offset=".5" stop-color="{color}"/>'
        f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="frame"><rect width="{width}" height="{height}" rx="12"/></clipPath></defs>',
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>',
        f'<rect width="{width}" height="{height}" rx="12" fill="url(#glow)"/>',
        f'<g clip-path="url(#frame)"><rect x="-220" y="0" width="220" height="3" fill="url(#sweep)">'
        f'<animate attributeName="x" values="-220;{width};{width}" keyTimes="0;.6;1" dur="4.5s" repeatCount="indefinite"/></rect></g>',
        text(26, 36, kicker.upper(), 11, color, MONO, 700, "start", 'letter-spacing="2.4"'),
        text(26, 72, name, 25, TEXT, SANS, 800),
        f'<rect x="{width - 24 - status_width}" y="18" width="{status_width}" height="24" rx="12" fill="{status_color}" fill-opacity=".12" stroke="{status_color}" stroke-opacity=".5"/>',
        pulse(width - 24 - status_width + 14, 30, status_color, 3.5, 1.6),
        text(width - 24 - status_width / 2 + 6, 34, status, 10.5, status_color, MONO, 700, "middle", 'letter-spacing="1"'),
    ]
    for index, line in enumerate(wrap(desc, 58)[:3]):
        body.append(text(26, 104 + index * 23, line, 15, SOFT))
    body.append(text(26, 184, detail, 12.5, MUTED, MONO))
    body.append(chips(26, height - 48, stack, color))
    body.append(diagram(color, nodes, branches))
    save(f"project-{slug}.svg", svg(width, height, "\n".join(body), f"{name}: {desc}"))


def stack_card() -> None:
    width, height = 880, 300
    groups = [
        ("FRONTEND", ["Angular", "TypeScript", "React", "HTML", "CSS"], CYAN),
        ("BACKEND", ["C# / .NET", "Node.js", "NestJS", "FastAPI"], VIOLET),
        ("BANCOS DE DADOS", ["PostgreSQL", "MongoDB", "Redis"], GREEN),
        ("QUALIDADE", ["Playwright", "Vitest", "xUnit"], ORANGE),
        ("INFRA E DEPLOY", ["Docker", "Git", "GitHub Actions", "Vercel", "Railway"], PINK),
    ]
    body = [f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>',
            shimmer(width, height, "stack", 12, 10)]
    for index, (label, items, color) in enumerate(groups):
        y = 54 + index * 48
        body.append(text(28, y, label, 12, color, MONO, 700, "start", 'letter-spacing="1.5"'))
        x = 226
        for item in items:
            chip_w = round(len(item) * 7.1 + 24)
            body.append(
                f'<rect x="{x}" y="{y - 19}" width="{chip_w}" height="27" rx="7" fill="{PANEL_ALT}" stroke="{BORDER}"/>'
                f'<rect x="{x}" y="{y - 19}" width="3" height="27" rx="1.5" fill="{color}"/>'
                + text(x + chip_w / 2 + 1, y - 1, item, 11.5, TEXT, MONO, 500, "middle")
            )
            x += chip_w + 8
    save("stack.svg", svg(width, height, "\n".join(body), "Tecnologias organizadas por área",
                          "Frontend, backend, bancos de dados, qualidade e infraestrutura."))


# ------------------------------------------------------------------ rodapé
def footer() -> None:
    width, height = 1200, 150
    body = f"""
<defs><linearGradient id="wave" x1="0" x2="1"><stop offset="0" stop-color="{VIOLET_DARK}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient></defs>
<path fill="url(#wave)" fill-opacity=".18" d="M0 70C200 30 400 110 600 70S1000 30 1200 70V150H0Z"><animate attributeName="d" dur="9s" repeatCount="indefinite" values="M0 70C200 30 400 110 600 70S1000 30 1200 70V150H0Z;M0 80C200 110 400 30 600 80S1000 110 1200 60V150H0Z;M0 70C200 30 400 110 600 70S1000 30 1200 70V150H0Z"/></path>
<path fill="url(#wave)" fill-opacity=".35" d="M0 100C250 80 450 130 650 100S1000 80 1200 105V150H0Z"><animate attributeName="d" dur="7s" repeatCount="indefinite" values="M0 100C250 80 450 130 650 100S1000 80 1200 105V150H0Z;M0 105C250 125 450 85 650 108S1000 125 1200 95V150H0Z;M0 100C250 80 450 130 650 100S1000 80 1200 105V150H0Z"/></path>
<path d="M421 30l5 5 9-10" fill="none" stroke="{GREEN}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
<text x="446" y="35" font-family="{MONO}" font-size="14" xml:space="preserve"><tspan fill="{MUTED}">deploy concluído · </tspan><tspan fill="{TEXT}" font-weight="700">obrigado pela visita</tspan></text>
"""
    save("footer.svg", svg(width, height, body, "Obrigado pela visita"))


def main() -> None:
    for name in STALE:
        (OUT / name).unlink(missing_ok=True)
    header()
    title("about", "whoami", "Sobre", CYAN)
    title("projects", "ls projetos/ --destaque", "Projetos", VIOLET)
    title("stack", "cat stack.json", "Tecnologias", GREEN)
    title("activity", "git log --stat --all", "Atividade", ORANGE)
    title("contact", "./contato.sh", "Contato", PINK)
    about()
    project(
        "cliniarc", "SaaS · Gestão clínica", "CliniArc",
        "Recepção, agenda, confirmações por WhatsApp, prontuário e financeiro para a rotina de clínicas e consultórios.",
        "Integra WhatsApp via Evolution API.",
        ["React", "TypeScript", "Node.js", "MongoDB", "WhatsApp"], CYAN,
        "DEMO ONLINE", GREEN,
        [("Frontend", "Vercel"), ("API", "Railway"), ("MongoDB", "Atlas")],
        [(1, "Evolution", "WhatsApp")],
    )
    project(
        "nexo", "Web · Finanças pessoais", "Nexo Finance",
        "Contas, transações, cartões e faturas em um só lugar, com dashboards e um assistente que propõe lançamentos para revisão antes de salvar.",
        "Inclui modo de demonstração isolado.",
        ["Next.js", "TypeScript", "FastAPI", "PostgreSQL", "Redis", "Playwright"], GREEN,
        "DEMO ONLINE", GREEN,
        [("Next.js", "web"), ("FastAPI", "API"), ("PostgreSQL", "dados")],
        [(1, "Redis", "rate limit")],
    )
    project(
        "notas-fiscais", "Full Stack · Faturamento", "Sistema de Notas Fiscais",
        "Cadastro de produtos e emissão de notas com baixa de estoque transacional, idempotência e controle de concorrência.",
        "Serviços independentes de faturamento e estoque.",
        ["Angular", "ASP.NET Core", "PostgreSQL", "Docker", "Vitest", "xUnit"], ORANGE,
        "CÓDIGO PÚBLICO", VIOLET,
        [("Angular", "frontend"), ("Billing", "ASP.NET Core"), ("Inventory", "ASP.NET Core")],
        [(1, "billing_db", "PostgreSQL"), (2, "inventory_db", "PostgreSQL")],
    )
    stack_card()
    footer()
    print("ok")


if __name__ == "__main__":
    main()
