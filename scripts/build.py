#!/usr/bin/env python3
"""Draws every picture on the profile. Standard library only.

  build.py            redraw the hero from live GitHub data (needs GITHUB_TOKEN)
  build.py --tiles    redraw the project tiles too
  build.py --cal FILE use a saved contribution calendar instead of the API
"""
import datetime as dt
import json
import math
import os
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = json.loads((ROOT / "scripts/glyphs.json").read_text())
USER = "percentej"

# Two hues, nothing else.
CLAY, EMBER, PEACH, PALE = "#D97757", "#B9502E", "#F2B79F", "#FCEEE7"
NAVY, BLUE, SKY = "#13233F", "#2F5C99", "#9DBDE3"

STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


# ---------- type, drawn as outlines so it looks the same everywhere ----------

def width(s, size, font="text"):
    f = FONT[font]
    return sum(f["g"][c][0] + f["k"].get(s[i:i + 2], 0) for i, c in enumerate(s)) * size / 1000


def text(s, x, y, size, fill, font="text", anchor="start"):
    f, k, cx, out = FONT[font], size / 1000, 0, []
    if anchor != "start":
        x -= width(s, size, font) / (2 if anchor == "middle" else 1)
    for i, c in enumerate(s):
        w, d = f["g"][c]
        if d:
            out.append(f'<path transform="translate({cx} 0)" d="{d}"/>')
        cx += w + f["k"].get(s[i:i + 2], 0)
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.4f})" fill="{fill}">{"".join(out)}</g>'


def tej(x, y, size, fill):
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 1000:.4f})" fill="{fill}" d="{FONT["tej"][1]}"/>'


def svg(w, h, label, css, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
            f"<style>{css}{STILL}</style>{body}</svg>\n")


# ---------- hero ----------

def weeks_from(cal):
    days = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]][-364:]
    return [sum(days[i:i + 7]) for i in range(0, 364, 7)]


def sun(cx, cy, core, r0, r1, vals, top, fill, stroke, phase):
    out = [f'<circle cx="{cx}" cy="{cy}" r="{core}" fill="{fill}"/>']
    for i, v in enumerate(vals):
        a = 2 * math.pi * i / len(vals) - math.pi / 2
        end = r0 + 0.1 + (r1 - r0) * math.sqrt(v / top)
        c, s = math.cos(a), math.sin(a)
        out.append(
            f'<path class="r" pathLength="1" style="animation-delay:{phase + i * .035:.2f}s,{phase + 2 + i * .16:.2f}s" '
            f'stroke="{PALE if v else PEACH}" stroke-width="{stroke}" '
            f'd="M{cx + r0 * c:.1f} {cy + r0 * s:.1f}L{cx + end * c:.1f} {cy + end * s:.1f}"/>')
    return "".join(out)


HERO_CSS = """
.r{stroke-linecap:round;stroke-dasharray:1 2;animation:grow .9s cubic-bezier(.2,.9,.3,1.2) backwards,glow 8.32s ease-in-out infinite}
.s{stroke-dasharray:1 2;animation:grow 1.4s cubic-bezier(.5,0,.1,1) backwards}
@keyframes grow{from{stroke-dashoffset:1}}
@keyframes glow{0%,14%,100%{opacity:1}7%{opacity:.35}}
"""


def percent(ox, oy, k, weeks, year):
    """The % sign. Suns: 26 weeks each. Slash: how much of the year is gone."""
    top = max(max(weeks), 1)
    x0, y0, x1, y1 = 185, 505, 460, 95
    xe, ye = x0 + (x1 - x0) * year, y0 + (y1 - y0) * year
    return (f'<g transform="translate({ox} {oy}) scale({k})" stroke-linecap="round">'
            f'<path d="M{x0} {y0}L{x1} {y1}" stroke="{EMBER}" stroke-width="46"/>'
            f'<path class="s" pathLength="1" d="M{x0} {y0}L{xe:.1f} {ye:.1f}" stroke="{NAVY}" stroke-width="46"/>'
            + sun(190, 195, 48, 72, 140, weeks[:26], top, PALE, 11, .2)
            + sun(455, 405, 48, 72, 140, weeks[26:], top, NAVY, 11, .7) + "</g>")


def hero(weeks, year):
    label = "%tej. Tej is Sanskrit for radiance. The percent sign is drawn from the last 52 weeks of GitHub activity."
    b = f'<rect width="1200" height="640" rx="32" fill="{CLAY}"/>' + percent(5, 0, 1, weeks, year)
    b += text("tej", 640, 430, 430, PALE, "display")
    b += tej(62, 592, 58, NAVY) + text("tej, Sanskrit for radiance", 62 + FONT["tej"][0] * .058 + 20, 590, 27, NAVY)
    b += text("one ray = one week of my GitHub", 1138, 590, 27, NAVY, anchor="end")
    wide = svg(1200, 640, label, HERO_CSS, b)

    b = f'<rect width="720" height="1020" rx="36" fill="{CLAY}"/>' + percent(-20, -30, 1.12, weeks, year)
    b += text("tej", 660, 815, 330, PALE, "display", "end")
    b += tej(48, 958, 80, NAVY) + text("Sanskrit for radiance", 48 + FONT["tej"][0] * .08 + 24, 956, 40, NAVY)
    return wide, svg(720, 1020, label, HERO_CSS, b)


# ---------- project tiles: every drawing is circles and slashes ----------

def art_termibase(fg, a, b, bg):
    css = """.l{animation:l 7s ease-in-out infinite}.m{animation:m 7s ease-in-out infinite}
@keyframes l{0%,100%{transform:translateX(-62px)}35%,70%{transform:none}}@keyframes m{0%,100%{transform:translateX(62px)}35%,70%{transform:none}}"""
    return css, (f'<clipPath id="k"><circle class="l" cx="245" cy="150" r="98"/></clipPath>'
                 f'<circle class="l" cx="245" cy="150" r="98" fill="{a}"/><circle class="m" cx="355" cy="150" r="98" fill="{b}"/>'
                 f'<g clip-path="url(#k)"><circle class="m" cx="355" cy="150" r="98" fill="{fg}"/></g>')


def art_draftroom(fg, a, b, bg):
    css = ".u{animation:u 6s cubic-bezier(.3,1.4,.5,1) infinite}@keyframes u{0%,100%{transform:translateY(0)}20%,80%{transform:translateY(var(--h))}}"
    o = f'<path d="M170 186L300 121L430 186L300 251Z" fill="none" stroke="{b}" stroke-width="7" stroke-linejoin="round"/>'
    for i, (x, y, r, h, c, d) in enumerate([(300, 121, 40, 58, a, b), (170, 186, 46, 34, fg, b), (430, 186, 46, 84, a, b), (300, 251, 40, 26, fg, b)]):
        ry = r / 2
        o += (f'<clipPath id="d{i}"><path d="M{x - r} -60H{x + r}V{y}A{r} {ry} 0 0 1 {x - r} {y}Z"/></clipPath><g clip-path="url(#d{i})">'
              f'<g class="u" style="--h:-{h}px;animation-delay:{i * .25}s"><path d="M{x - r} {y}V{y + 130}H{x + r}V{y}Z" fill="{d}"/>'
              f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{ry}" fill="{c}"/></g></g>')
    return css, o


def art_noirwrit(fg, a, b, bg):
    css = ".p{animation:p 1.5s linear infinite}@keyframes p{to{transform:translate(-90px,150px)}}"
    rain = "".join(f'<path d="M{x} {y}l-15 25"/>' for x, y in
                   [(75 + i * 74 - (j % 2) * 37 - j * 30, -140 + j * 50) for j in range(9) for i in range(11)])
    return css, (f'<circle cx="300" cy="150" r="104" fill="{a}"/><circle cx="262" cy="118" r="17" fill="{EMBER}" opacity=".45"/>'
                 f'<circle cx="332" cy="196" r="26" fill="{EMBER}" opacity=".45"/><circle cx="345" cy="108" r="10" fill="{EMBER}" opacity=".45"/>'
                 f'<g mask="url(#w)"><g class="p" stroke="{b}" stroke-width="5" stroke-linecap="round">{rain}</g></g>'
                 '<linearGradient id="n" x2="0" y2="1"><stop offset=".72" stop-color="#fff"/><stop offset=".95"/></linearGradient>'
                 '<mask id="w" maskUnits="userSpaceOnUse" x="0" y="-20" width="600" height="320"><rect y="-20" width="600" height="320" fill="url(#n)"/></mask>')


def art_passport(fg, a, b, bg):
    css = """.t{animation:t 5s cubic-bezier(.7,0,.3,1) infinite}.g{animation:g 5s ease-out infinite;transform-origin:420px 150px}
@keyframes t{0%,12%{transform:none}52%,88%{transform:translateX(240px);opacity:1}94%{transform:translateX(240px);opacity:0}95%{transform:none;opacity:0}100%{transform:none}}
@keyframes g{0%,48%{transform:scale(1)}54%{transform:scale(1.09)}62%,100%{transform:scale(1)}}"""
    ring = lambda x, c: "".join(f'<circle cx="{x}" cy="150" r="{r}" fill="none" stroke="{c}" stroke-width="13"/>' for r in (92, 64))
    return css, (f'<path d="M332 40L268 260" stroke="{b}" stroke-width="13" stroke-linecap="round" stroke-dasharray="1 26"/>'
                 + ring(180, fg) + f'<g class="g">{ring(420, a)}</g><circle class="t" cx="180" cy="150" r="33" fill="{b}"/>')


def art_bitecheck(fg, a, b, bg):
    css = """.c{animation:c .7s ease-in-out infinite alternate;transform-origin:215px 150px}.e{animation:e .7s ease-in-out infinite alternate;transform-origin:215px 150px}
.f{animation:f 1.4s linear infinite}@keyframes c{from{transform:rotate(-34deg)}to{transform:rotate(-3deg)}}@keyframes e{from{transform:rotate(34deg)}to{transform:rotate(3deg)}}
@keyframes f{to{transform:translateX(-96px)}}"""
    dots = "".join(f'<circle cx="{262 + i * 96}" cy="150" r="17"/>' for i in range(5))
    return css, (f'<clipPath id="b"><path d="M250 0H600V300H250Z"/></clipPath><g clip-path="url(#b)"><g class="f" fill="{b}">{dots}</g></g>'
                 f'<path class="c" transform="rotate(-34 215 150)" d="M110 150A105 105 0 0 1 320 150Z" fill="{a}"/>'
                 f'<path class="e" transform="rotate(34 215 150)" d="M110 150A105 105 0 0 0 320 150Z" fill="{a}"/>'
                 f'<circle cx="215" cy="92" r="12" fill="{bg}"/>')


def art_bufferlab(fg, a, b, bg):
    css = """.q{animation:q 4s linear infinite}.x{animation:x 4s linear infinite}
@keyframes q{0%{transform:translate(-290px,-203px)}88%{opacity:1}100%{transform:translate(280px,196px);opacity:0}}
@keyframes x{0%{transform:translate(-290px,-203px)}44%{transform:translate(32px,22px);opacity:1}72%{transform:translate(20px,190px);opacity:0}100%{transform:translate(20px,190px);opacity:0}}"""
    balls = "".join(f'<circle class="{"x" if i == 3 else "q"}" style="animation-delay:-{i * .667:.2f}s" cx="240" cy="78" r="19" '
                    f'transform="translate({i * 77 - 200} {i * 54 - 140})" fill="{a if i == 3 else b}"/>' for i in range(6))
    return css, (f'<path d="M-60 -103L520 303" stroke="{fg}" stroke-width="9" stroke-linecap="round"/>{balls}'
                 f'<circle cx="386" cy="180" r="50" fill="none" stroke="{a}" stroke-width="22"/>')


# file, name, two lines of plain description, palette (bg, ink, fg, a, b), drawing
TILES = [
    ("termibase", "TermiBase", ("Learn SQL by watching a query", "get parsed, planned and run."), (NAVY, PALE, PALE, CLAY, BLUE), art_termibase),
    ("draftroom", "draftroom", ("Your coding agent builds your", "software as a tiny 3D world."), (CLAY, NAVY, PALE, PALE, NAVY), art_draftroom),
    ("noirwrit", "noirwrit", ("A small language model I trained", "to write detective novels offline."), (NAVY, PALE, PALE, PEACH, BLUE), art_noirwrit),
    ("neural-passport", "neural-passport", ("Moves a skill from one language", "model to another, no retraining."), (PALE, NAVY, CLAY, NAVY, EMBER), art_passport),
    ("bitecheck", "bitecheck", ("Breaks your code on purpose to", "see if your tests notice."), (CLAY, NAVY, PALE, PALE, NAVY), art_bitecheck),
    ("bufferlab", "bufferlab", ("Measure your network, then see", "how it copes under load."), (NAVY, PALE, BLUE, CLAY, PALE), art_bufferlab),
]


def tile(name, lines, pal, art, right):
    """The gutter is part of the picture, so the grid stays even at any width."""
    bg, ink, fg, a, b = pal
    css, body = art(fg, a, b, bg)
    label = f"{name}: {' '.join(lines)}"

    def frame(h, inner):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-12 if right else 0} -12 612 {h + 24}" role="img" aria-label="{label}">'
                f'<style>{css}{STILL}</style><clipPath id="z"><rect width="600" height="{h}" rx="28"/></clipPath><g clip-path="url(#z)">'
                f'<rect width="600" height="{h}" fill="{bg}"/><g transform="translate(0 14)">{body}</g>{inner}</g></svg>\n')

    wide = frame(478, text(name, 40, 374, 44, ink, "display") + text(lines[0], 40, 414, 26, ink) + text(lines[1], 40, 445, 26, ink))
    return wide, frame(440, text(name, 300, 392, 68, ink, "display", "middle"))


# ---------- main ----------

def fetch():
    q = {"query": '{user(login:"%s"){contributionsCollection{contributionCalendar{weeks{contributionDays{contributionCount}}}}}}' % USER}
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps(q).encode(),
                                 {"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme"})
    return json.load(urllib.request.urlopen(req, timeout=30))


def main(argv):
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    data = json.loads(pathlib.Path(argv[argv.index("--cal") + 1]).read_text()) if "--cal" in argv else fetch()
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    today = dt.date.today()
    first, nxt = dt.date(today.year, 1, 1), dt.date(today.year + 1, 1, 1)
    year = float(argv[argv.index("--year") + 1]) if "--year" in argv else ((today - first).days + 1) / (nxt - first).days
    wide, small = hero(weeks_from(cal), year)
    (out / "hero.svg").write_text(wide)
    (out / "hero-small.svg").write_text(small)
    if "--tiles" in argv:
        for i, (slug, name, lines, pal, art) in enumerate(TILES):
            wide, small = tile(name, lines, pal, art, i % 2)
            (out / f"{slug}.svg").write_text(wide)
            (out / f"{slug}-small.svg").write_text(small)


if __name__ == "__main__":
    main(sys.argv[1:])
