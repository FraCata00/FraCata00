# /// script
# dependencies = ["brotli", "fonttools", "uharfbuzz"]
# ///
"""Draws the images of README.md in images/, for the light and the dark theme.

The fonts, the query and the map come from a copy of the portfolio, after `npm ci`:

    uv run draw.py <folder of FraCata00/fracata00.github.io>

The text becomes outlines, because GitHub loads no fonts for an image. A "-phone"
image replaces a wide one on a narrow screen, where its text would be too small.
"""

import io
import json
import math
import subprocess
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

SITE = Path(sys.argv[1])
OUT = Path(__file__).parent / "images"

# The colours of the portfolio: gruvbox, on ivory in the light theme.
THEMES = {
    "light": {
        "paper": "#faf7ef", "bar": "#ebe4d3", "range": "#f3eee1", "rule": "#dcd3c0", "ink": "#3c3836",
        "soft": "#665c54", "accent": "#af3a03", "green": "#6b660c", "yellow": "#b57614",
        "series": ["#9d0006", "#af3a03", "#427b58", "#076678", "#8f3f71"],
        "fields": {"web": "#29535d", "app": "#43654d", "sensors": "#8a6526", "calls": "#6f3b59", "places": "#7a3a34"},
    },
    "dark": {
        "paper": "#282828", "bar": "#3c3836", "range": "#32302f", "rule": "#504945", "ink": "#ebdbb2",
        "soft": "#bdae93", "accent": "#fe8019", "green": "#b8bb26", "yellow": "#fabd2f",
        "series": ["#fb4934", "#fe8019", "#8ec07c", "#83a598", "#d3869b"],
        "fields": {"web": "#1e3f46", "app": "#2e4639", "sensors": "#5d4726", "calls": "#4f2e42", "places": "#542d29"},
    },
}
TINTS = {"web": "#a9c4bb", "app": "#a9d197", "sensors": "#fbd06a", "calls": "#e6aebd", "places": "#fba698"}
CODE = {"tk": "#fb4934", "ts": "#b8bb26", "tf": "#8ec07c", "tn": "#d3869b", "tt": "#fabd2f"}
CODE_BG, CODE_FG, CREAM, ORANGE = "#1d2021", "#ebdbb2", "#faf7ef", "#fe8019"

CARDS = {
    "web": ("interpreting-platform", ["One platform, from the", "request to the invoice"], "Django, Nuxt 4"),
    "app": ("interpreter-app", ["The phone rings,", "an interpreter answers"], "Flutter, Dart, Patrol"),
    "sensors": ("monitoring-platform", ["From the sensor", "to the chart"], "Django, PostgreSQL, Celery"),
    "calls": ("call-recordings", ["Did anyone answer?"], "Python, FastAPI, faster-whisper"),
}
TOOLS = {
    "Backend": "Python, Django, DRF, Celery, FastAPI",
    "Data": "PostgreSQL, Redis, SQLite, NumPy",
    "AI": "Claude Code, Ollama, faster-whisper",
    "Web": "TypeScript, Vue 3, Nuxt 4, Vuetify, ECharts",
    "Mobile": "Flutter, Dart, Patrol",
    "Tests": "pytest, factory_boy",
    "Ship": "Docker, Traefik, Gunicorn, GitLab CI/CD",
    "OS": "Arch Linux (btw)",
    "Editor": "Neovim, VS Code",
}


def load_font(path, **axes):
    ttf = TTFont(SITE / "node_modules" / path)
    ttf.flavor = None
    data = io.BytesIO()
    ttf.save(data)
    font = hb.Font(hb.Face(data.getvalue()))
    if axes:
        font.set_variations(axes)
    return font


FONTS = {
    "serif": load_font("@fontsource-variable/fraunces/files/fraunces-latin-opsz-normal.woff2", opsz=100, wght=500),
    "sans": load_font("@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-400-normal.woff2"),
    "medium": load_font("@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-500-normal.woff2"),
    "mono": load_font("@fontsource/jetbrains-mono/files/jetbrains-mono-latin-400-normal.woff2"),
}
QUERY = json.loads(subprocess.check_output([
    "node", "--input-type=module", "-e",
    "import { highlight } from './src/highlight.js'; import { heroCode } from './src/data/code.js';"
    "console.log(JSON.stringify(highlight(heroCode)))",
], cwd=SITE))
PLACES = [(x, y) for p in json.loads((SITE / "src/data/comuni.json").read_text()) for _, _, x, y in p["comuni"]]


class Svg:
    def __init__(self, width, height, label, css=""):
        self.width, self.height, self.label, self.css = width, height, label, css
        self.glyphs, self.body = {}, []

    def add(self, *shapes):
        self.body += shapes

    def rect(self, x, y, width, height, fill, more=""):
        self.add(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{fill}" {more}/>')

    def text(self, x, y, text, font, size, fill, tracking=0):
        """Returns where the text ends."""
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(FONTS[font], buffer, {"liga": False, "calt": False} if font == "mono" else {})
        scale, at, uses = size / FONTS[font].face.upem, 0, []
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
            key = font, info.codepoint
            if key not in self.glyphs:
                pen = SVGPathPen(None, ntos=lambda value: str(round(value)))
                FONTS[font].draw_glyph_with_pen(info.codepoint, pen)
                self.glyphs[key] = f"g{len(self.glyphs)}", pen.getCommands()
            name, path = self.glyphs[key]
            if path:
                uses.append(f'<use href="#{name}" x="{round(at + position.x_offset)}"/>')
            at += position.x_advance + tracking / scale
        self.add(f'<g fill="{fill}" transform="translate({x:.1f} {y}) scale({scale:.5f} {-scale:.5f})">{"".join(uses)}</g>')
        return x + at * scale

    def save(self, name):
        glyphs = "".join(f'<path id="{i}" d="{path}"/>' for i, path in self.glyphs.values() if path)
        (OUT / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" role="img">'
            f"<title>{self.label}</title><style>{self.css}</style>"
            f'<defs>{glyphs}<clipPath id="c"><rect width="{self.width}" height="{self.height}" rx="14"/></clipPath></defs>'
            f'<g clip-path="url(#c)">{"".join(self.body)}</g></svg>\n')


def curve(svg, f, x0, x1, steps, stroke, width=2.6):
    points = " ".join(f"{x0 + (x1 - x0) * i / steps:.1f},{f(i / steps):.1f}" for i in range(steps + 1))
    svg.add(f'<polyline points="{points}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"/>')


def query(svg, left, y, size, leading):
    x = left
    for part in QUERY:
        for i, chunk in enumerate(part["text"].split("\n")):
            if i:
                x, y = left, y + leading
            if chunk:
                x = svg.text(x, y, chunk, "mono", size, CODE.get(part.get("type"), CODE_FG))


def sensors(svg, theme, x0, x1, top, gap, height, out_at, count):
    """The readings of the sensors. The first has one outside the limits."""
    for i, color in enumerate(theme["series"][:count]):
        def reading(t):
            spike = height * 2.6 * math.exp(-(((t - out_at) / 0.012) ** 2)) if i == 0 else 0
            return top + i * gap + height * math.sin(t * (11 - i * 1.2) + i * 1.7) + 2 * math.sin(t * 70 + i) - spike
        curve(svg, reading, x0, x1, 220, color)
        if i == 0:
            out = reading(out_at)
    x = x0 + (x1 - x0) * out_at
    svg.add(f'<circle cx="{x:.0f}" cy="{out:.0f}" r="6" fill="{theme["paper"]}" stroke="{theme["series"][0]}" stroke-width="3"/>')
    return x, out


def handle(svg, x, y, arrows):
    svg.add(f'<circle cx="{x}" cy="{y}" r="20" fill="{ORANGE}"/>',
            f'<path d="{arrows}" fill="none" stroke="{CODE_BG}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>')


def header(theme, name):
    # The chart covers the query once, when the page opens.
    svg = Svg(880, 410, "Francesco Cataldo, full-stack developer in Turin",
              "@keyframes open{from{transform:translateX(440px)}}"
              "#chart{animation:open 1.6s .4s cubic-bezier(.3,0,.1,1) backwards}"
              "@media(prefers-reduced-motion:reduce){#chart{animation:none}}")
    svg.rect(0, 0, 880, 410, theme["paper"])
    svg.text(40, 88, "Francesco Cataldo", "serif", 66, theme["ink"], -1.2)
    svg.text(42, 126, "Full-stack developer in Turin, mostly Python and Django", "medium", 21, theme["accent"])
    svg.rect(0, 160, 880, 250, CODE_BG)
    query(svg, 40, 195, 14.5, 19.6)
    svg.add('<g id="chart">')
    svg.rect(440, 160, 440, 250, theme["range"])
    svg.add(*(f'<path d="M440 {y}h440" stroke="{theme["rule"]}"/>' for y in range(210, 410, 50)))
    x, y = sensors(svg, theme, 440, 880, 204, 42, 13, 0.68, 5)
    svg.add(f'<path d="M{x:.0f} {y + 8:.0f}V410" stroke="{theme["soft"]}" stroke-dasharray="3 5"/>')
    svg.rect(437, 160, 5, 250, ORANGE)
    handle(svg, 440, 285, "M436 277l-8 8 8 8M444 277l8 8-8 8")
    svg.add("</g>")
    svg.save(f"header-{name}")

    svg = Svg(440, 560, "Francesco Cataldo, full-stack developer in Turin")
    svg.rect(0, 0, 440, 560, theme["paper"])
    svg.text(24, 66, "Francesco Cataldo", "serif", 48, theme["ink"], -0.9)
    svg.text(25, 100, "Full-stack developer in Turin,", "medium", 20, theme["accent"])
    svg.text(25, 126, "mostly Python and Django", "medium", 20, theme["accent"])
    svg.rect(0, 152, 440, 250, CODE_BG)
    query(svg, 24, 184, 15.5, 19.8)
    svg.rect(0, 402, 440, 158, theme["range"])
    sensors(svg, theme, 0, 440, 448, 30, 9, 0.68, 4)
    svg.rect(0, 400, 440, 5, ORANGE)
    handle(svg, 384, 402, "M376 398l8-8 8 8M376 406l8 8 8-8")
    svg.save(f"header-phone-{name}")


def drawing(svg, key, field):
    tint = TINTS[key]
    line = f'fill="none" stroke="{tint}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
    if key == "web":
        for i, (x, width) in enumerate([(150, 120), (210, 150), (170, 90), (280, 110)]):
            svg.rect(x, 112 + i * 24, width, 15, tint, f'rx="4" opacity="{1 if i == 1 else 0.38}"')
        svg.add(f'<path d="M222 143l5 5 9-10" {line.replace(tint, field)}/>')
    elif key == "app":
        svg.add(f'<rect x="318" y="106" width="74" height="140" rx="13" {line}/><path d="M345 118h20" {line}/>',
                f'<circle cx="355" cy="176" r="15" fill="{tint}"/>')
        for r in (52, 70, 88):
            svg.add(f'<path d="M{355 - r * 0.94:.0f} {176 - r * 0.34:.0f}a{r} {r} 0 0 0 0 {r * 0.68:.0f}" {line} opacity="{1.3 - r / 85:.2f}"/>')
    elif key == "sensors":
        def reading(t):
            return 156 - 18 * math.sin(t * 9) - 5 * math.sin(t * 31) - 30 * math.exp(-(((t - 0.72) / 0.05) ** 2))
        svg.rect(0, 130, 434, 48, tint, 'opacity=".16"')
        curve(svg, reading, 0, 434, 120, tint, 3)
        svg.add(f'<circle cx="312" cy="{reading(0.72):.0f}" r="7" fill="{CREAM}"/>')
    elif key == "calls":
        for i in range(52):
            height, live = 6 + 38 * abs(math.sin(i * 0.9) * math.cos(i * 0.37)), 30 <= i < 41
            svg.rect(f"{24 + i * 7.5:.1f}", f"{148 - height / 2:.1f}", 4, f"{height:.1f}", CREAM if live else tint,
                     f'rx="2" opacity="{1 if live else 0.45}"')


def cards(theme, name):
    for key, (file, title, stack) in CARDS.items():
        svg = Svg(434, 224, " ".join(title))
        svg.rect(0, 0, 434, 224, theme["fields"][key])
        for i, line in enumerate(title):
            svg.text(24, 46 + i * 31, line, "serif", 28, CREAM, -0.4)
        drawing(svg, key, theme["fields"][key])
        svg.text(24, 208, stack, "medium", 15, CREAM)
        svg.save(f"{file}-{name}")


def italy(svg, x, y, height, cell):
    """A dot for each municipality, or one for those in the same cell."""
    dots = {(px // cell, py // cell): (px, py) for px, py in PLACES}.values()
    xs, ys = zip(*PLACES)
    scale = height / (max(ys) - min(ys))
    svg.add(f'<path transform="translate({x - (min(xs) + max(xs)) / 2 * scale:.1f} {y - (min(ys) + max(ys)) / 2 * scale:.1f}) scale({scale:.3f})"'
            f' d="{"".join(f"M{px} {py}h0" for px, py in dots)}" stroke="{TINTS["places"]}" stroke-width="{2.5 / scale:.1f}" stroke-linecap="round"/>')


def places(theme, name):
    label, title = "django-istat-italian-places", ["Every Italian municipality,", "as a Django model"]
    svg = Svg(880, 300, label)
    svg.rect(0, 0, 880, 300, theme["fields"]["places"])
    italy(svg, 690, 150, 268, 9)
    for i, line in enumerate(title):
        svg.text(36, 76 + i * 44, line, "serif", 40, CREAM, -0.7)
    svg.text(36, 156, "The official ISTAT data, with admin and API", "sans", 17, CREAM)
    svg.rect(36, 196, 432, 44, CODE_BG, 'rx="8"')
    svg.text(svg.text(54, 223.5, "pip install ", "mono", 16, CODE["tt"]), 223.5, label, "mono", 16, CODE_FG)
    svg.text(36, 272, "Data and boundaries: ISTAT, CC BY 4.0", "sans", 14, CREAM)
    svg.save(f"italian-places-{name}")

    svg = Svg(440, 400, label)
    svg.rect(0, 0, 440, 400, theme["fields"]["places"])
    italy(svg, 318, 236, 210, 12)
    for i, line in enumerate(title):
        svg.text(24, 56 + i * 36, line, "serif", 33, CREAM, -0.5)
    for i, line in enumerate(["The official", "ISTAT data,", "with admin", "and API"]):
        svg.text(24, 176 + i * 25, line, "sans", 18, CREAM)
    svg.text(24, 334, "ISTAT, CC BY 4.0", "sans", 15, CREAM)
    svg.rect(0, 352, 440, 48, CODE_BG)
    svg.text(svg.text(24, 381, "pip install ", "mono", 16.5, CODE["tt"]), 381, label, "mono", 16.5, CODE_FG)
    svg.save(f"italian-places-phone-{name}")


def toolbox(theme, name, phone):
    width, size, leading, left, indent = (440, 15.5, 23, 18, 84) if phone else (880, 17, 29, 30, 110)
    lines = []
    for label, tools in TOOLS.items():
        line = ""
        for tool in tools.split(", "):
            if phone and line and len(f"{line}, {tool},") > 35:
                lines.append((label, line + ","))
                label, line = "", tool
            else:
                line = f"{line}, {tool}" if line else tool
        lines.append((label, line))
    end = 118 + len(lines) * leading
    svg = Svg(width, end + 30, "Toolbox", "@keyframes blink{50%{opacity:0}}#cursor{animation:blink 1.1s steps(1) 6}"
              "@media(prefers-reduced-motion:reduce){#cursor{animation:none}}")
    svg.rect(0, 0, width, end + 30, theme["paper"])
    svg.rect(0, 0, width, 34, theme["bar"])
    for i, color in enumerate([theme["series"][0], theme["yellow"], theme["green"]]):
        svg.add(f'<circle cx="{22 + i * 19}" cy="17" r="6" fill="{color}"/>')

    def prompt(y, command=" "):
        x = svg.text(left, y, "francesco@turin", "mono", size, theme["green"])
        x = svg.text(x, y, " ~ $ ", "mono", size, theme["series"][3])
        svg.text(x, y, command, "mono", size, theme["ink"])
        return x
    prompt(68, "cat toolbox")
    for i, (label, tools) in enumerate(lines):
        if label:
            svg.text(left, 104 + i * leading, label, "mono", size, theme["accent"])
        svg.text(left + indent, 104 + i * leading, tools, "mono", size, theme["ink"])
    svg.rect(f"{prompt(end):.0f}", end - 14, 10, 18, theme["ink"], 'id="cursor"')
    if not phone:
        for i, color in enumerate([*theme["series"], theme["yellow"], theme["green"]]):
            svg.rect(668 + i * 26, end - 13, 26, 15, color)
    svg.save(f"toolbox-{'phone-' if phone else ''}{name}")


OUT.mkdir(exist_ok=True)
for name, theme in THEMES.items():
    header(theme, name)
    cards(theme, name)
    places(theme, name)
    toolbox(theme, name, phone=False)
    toolbox(theme, name, phone=True)
