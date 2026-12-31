#!/usr/bin/env python3
"""
Self-hosted Pixel Studio GitHub Profile README SVG generator.
Inspired by GitSkins Pixel Studio & Guneshbari/Guneshbari.

Supports two modes:
  1. Vercel serverless API:  /api/section?section=room|about|hud|header|card|activity|city
  2. Static CLI / Actions:   python api/section.py --out assets
"""
import argparse
import base64
import datetime as dt
import hashlib
import json
import math
import os
import random
import textwrap
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from xml.sax.saxutils import escape as esc

# ── Profile Configuration (override via environment variables) ───────────────
USER = os.environ.get("GH_USER", "notramm")
NAME = os.environ.get("GH_NAME", "Ram Muduli")
CITY = os.environ.get("GH_CITY", "India")
LAT = float(os.environ.get("GH_LAT", "20.5937"))
LON = float(os.environ.get("GH_LON", "78.9629"))
TZ_OFFSET_MIN = int(os.environ.get("GH_TZ_MINUTES", "330"))  # IST = +05:30
STATUS = os.environ.get(
    "GH_STATUS",
    "Full stack developer. Now building with GenAI and agents.",
)
TOKEN = os.environ.get("GITHUB_TOKEN", "")

# ── Palette & Typography ─────────────────────────────────────────────────────
FONT = "'Courier New', Courier, monospace"
THEMES = {
    "dark": dict(
        bg="#0d1117",
        card="#111820",
        line="#263241",
        green="#3ddc84",
        accent="#58a6ff",
        text="#e6edf3",
        muted="#8b949e",
        empty="#161b22",
    ),
    "light": dict(
        bg="#ffffff",
        card="#f6f8fa",
        line="#d0d7de",
        green="#1a7f37",
        accent="#0969da",
        text="#1f2328",
        muted="#656d76",
        empty="#ebedf0",
    ),
}

LANG_COLORS = {
    "Jupyter Notebook": "#da5b0b",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Python": "#3572A5",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "SQL": "#e38c00",
    "Lua": "#51a0ff",
    "QML": "#44a51c",
    "Shell": "#89e051",
    "Go": "#00ADD8",
    "Rust": "#dea584",
}

SKY_STOPS = [
    (-12, "#0c1224"),
    (-4, "#182442"),
    (2, "#d87d52"),
    (12, "#5ca6f2"),
    (35, "#3d8ee6"),
]

# ── Fallback Data (used when no GITHUB_TOKEN is set) ─────────────────────────
FALLBACK = dict(
    followers=15,
    repos=34,
    stars=71,
    commits=319,
    prs=22,
    best=19,
    cur=0,
    year=531,
    langs=["Jupyter Notebook", "JavaScript", "TypeScript", "HTML", "CSS", "Python", "SQL"],
    pinned=[
        (
            "LumosAI",
            "AI SaaS platform built with the PERN stack, Clerk, and Neon. Includes AI tools like article/blog generators, image generator, background & object remover, and resume analyzer.",
            2,
            "JavaScript",
        ),
        (
            "Sales-Insight-Dashboard-using-Power-BI",
            "Sales insights project using Powerbi and SQL",
            46,
            "",
        ),
        (
            "Zen---AI-website-builder",
            "Zen, An AI-Powered Website Builder",
            1,
            "TypeScript",
        ),
        (
            "Cricket-World-Cup-Data-Analytics",
            "The Cricket Data Analytics project is made on T-20 Cricket World Cup Data.",
            4,
            "Jupyter Notebook",
        ),
    ],
    log=[
        "LumosAI: feat: AI SaaS tools",
        "Zen: feat: website builder UI",
        "ipa-membership: feat: demo app",
        "ipa-membership: simplify flow",
        "CakeStoreWeb: update storefront",
        "MERN-Grocery: admin dashboard",
    ],
    weeks=None,
    city_days=None,
)

# ── Shared SVG Helpers & CSS ─────────────────────────────────────────────────
BASE_CSS = """
@keyframes tw{0%,100%{opacity:.2}50%{opacity:1}}
@keyframes pl{0%,100%{opacity:.78}50%{opacity:1}}
@keyframes cl{0%,100%{transform:translateX(-10px)}50%{transform:translateX(14px)}}
@keyframes rn{0%{transform:translateY(-8px);opacity:0}20%,85%{opacity:.85}100%{transform:translateY(145px);opacity:0}}
@keyframes sw{0%,100%{transform:rotate(-2deg)}50%{transform:rotate(2deg)}}
@keyframes st{0%{transform:translateY(2px);opacity:0}35%{opacity:.7}100%{transform:translateY(-12px);opacity:0}}
@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}
@keyframes zz{0%{transform:translate(0,4px);opacity:0}35%,70%{opacity:.9}100%{transform:translate(6px,-10px);opacity:0}}
@keyframes dh{to{stroke-dashoffset:-20}}
@keyframes fy{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
@keyframes shd{0%,100%{opacity:.25;transform:scaleX(1)}50%{opacity:.12;transform:scaleX(.85)}}
@keyframes bk{0%,49%{opacity:1}50%,100%{opacity:.2}}
@keyframes fl{0%,100%{opacity:.05}50%{opacity:.11}}
.tw{animation:tw 3s ease-in-out infinite}
.pl{animation:pl 2.8s ease-in-out infinite}
.cl{animation:cl 18s ease-in-out infinite}
.rn{animation:rn 1s linear infinite}
.sw{animation:sw 5s ease-in-out infinite}
.st{animation:st 2.6s ease-out infinite}
.sp{animation:spin 3600s linear infinite}
.sph{animation-duration:43200s}
.zz{animation:zz 3s ease-in-out infinite}
.dh{animation:dh 1.8s linear infinite}
.fy{animation:fy 3.2s ease-in-out infinite}
.shd{animation:shd 3.2s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
.bk{animation:bk 1.4s steps(1) infinite}
.fl{animation:fl 4s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""

PIXEL_GLYPHS = {
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "10000", "11110", "00001", "00001", "11110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ",": ("00000", "00000", "00000", "00000", "00000", "00110", "00100"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
}

_CACHE = {}


def R(x, y, w, h, f, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}" {extra}/>'


def svg(w, h, body, css=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" shape-rendering="crispEdges">'
        f"<style>{BASE_CSS}{css}</style>{body}</svg>"
    )


def blend(stops, v):
    if v <= stops[0][0]:
        return stops[0][1]
    if v >= stops[-1][0]:
        return stops[-1][1]
    for (v0, c0), (v1, c1) in zip(stops, stops[1:]):
        if v0 <= v <= v1:
            t = (v - v0) / (v1 - v0)
            rgb = [
                round(int(c0[i : i + 2], 16) * (1 - t) + int(c1[i : i + 2], 16) * t)
                for i in (1, 3, 5)
            ]
            return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
    return stops[-1][1]


def moon_pixels(cx, cy, phase=0.25, px=3):
    out = []
    for dy in range(-5, 6):
        for dx in range(-5, 6):
            if dx * dx + dy * dy <= 25:
                lit = dx > -2 if phase < 0.5 else dx < 2
                col = "#f5eec4" if lit else "#2b3654"
                out.append(R(cx + dx * px, cy + dy * px, px, px, col))
    return "".join(out)


def pixel_text(value, x, y, scale=4, color="#e6edf3"):
    out = ['<g shape-rendering="crispEdges">']
    cx = x
    for ch in str(value):
        glyph = PIXEL_GLYPHS.get(ch)
        if glyph:
            for r_i, row in enumerate(glyph):
                for c_i, bit in enumerate(row):
                    if bit == "1":
                        out.append(R(cx + c_i * scale, y + r_i * scale, scale, scale, color))
        cx += 6 * scale
    out.append("</g>")
    return "".join(out)


def identicon(seed, x, y, cell=12, lang=""):
    digest = hashlib.md5(seed.encode()).digest()
    fg = LANG_COLORS.get(lang, f"#{digest[0]:02x}{max(90, digest[1]):02x}{max(90, digest[2]):02x}")
    bg = "#1b2433"
    out = [R(x - 6, y - 6, cell * 5 + 12, cell * 5 + 12, bg, 'rx="6"')]
    for row in range(5):
        for col in range(3):
            if digest[row * 3 + col] % 2 == 0:
                out.append(R(x + col * cell, y + row * cell, cell, cell, fg))
                if col != 2:
                    out.append(R(x + (4 - col) * cell, y + row * cell, cell, cell, fg))
    return "".join(out)


def http_json(url, body=None, headers=None, timeout=5):
    key = (url, body)
    if key in _CACHE and time.time() - _CACHE[key][0] < 60:
        return _CACHE[key][1]
    h = {"User-Agent": "pixel-studio-readme", "Accept": "application/json"}
    if headers:
        h.update(headers)
    try:
        req = urllib.request.Request(url, data=body, headers=h)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
        _CACHE[key] = (time.time(), data)
        return data
    except Exception:
        return None


def gql(query):
    if not TOKEN:
        return None
    res = http_json(
        "https://api.github.com/graphql",
        json.dumps({"query": query}).encode(),
        {"Authorization": f"bearer {TOKEN}"},
    )
    return (res or {}).get("data", {}).get("user") if res else None


def streaks(days):
    daily = {}
    for d_str, cnt in days:
        daily[d_str] = max(daily.get(d_str, 0), int(cnt or 0))
    tz = dt.timezone(dt.timedelta(minutes=TZ_OFFSET_MIN))
    today = dt.datetime.now(tz).date()
    dated = sorted(
        (dt.date.fromisoformat(k), v)
        for k, v in daily.items()
        if dt.date.fromisoformat(k) <= today
    )
    best = run = 0
    prev = None
    for d_obj, cnt in dated:
        if prev is not None and d_obj != prev + dt.timedelta(days=1):
            run = 0
        run = run + 1 if cnt else 0
        best = max(best, run)
        prev = d_obj
    cur_d = today if daily.get(today.isoformat(), 0) > 0 else today - dt.timedelta(days=1)
    cur = 0
    while daily.get(cur_d.isoformat(), 0) > 0:
        cur += 1
        cur_d -= dt.timedelta(days=1)
    return best, cur


def load_github_data(d, fetch_live=True):
    if not fetch_live:
        return d
    if TOKEN:
        cal = "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}"
        q = f'''query{{user(login:"{USER}"){{
          followers{{totalCount}}
          repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,orderBy:{{field:STARGAZERS,direction:DESC}}){{
            totalCount
            nodes{{name description stargazerCount primaryLanguage{{name}} languages(first:3,orderBy:{{field:SIZE,direction:DESC}}){{nodes{{name}}}}}}
          }}
          pinnedItems(first:4,types:REPOSITORY){{
            nodes{{... on Repository{{name description stargazerCount primaryLanguage{{name}}}}}}
          }}
          contributionsCollection{{
            contributionYears totalCommitContributions totalPullRequestContributions {cal}
          }}
        }}}}'''
        prof = gql(q)
        if prof:
            cc = prof["contributionsCollection"]
            d["followers"] = prof["followers"]["totalCount"]
            d["repos"] = prof["repositories"]["totalCount"]
            nodes = prof["repositories"]["nodes"]
            d["stars"] = sum(n["stargazerCount"] for n in nodes)
            d["commits"] = cc["totalCommitContributions"]
            d["prs"] = cc["totalPullRequestContributions"]
            langs = {}
            for n in nodes:
                for l in (n.get("languages") or {}).get("nodes", []):
                    langs[l["name"]] = langs.get(l["name"], 0) + 1
            if langs:
                d["langs"] = sorted(langs, key=langs.get, reverse=True)[:10]
            pins = prof["pinnedItems"]["nodes"] or nodes[:4]
            d["pinned"] = [
                (
                    p["name"],
                    p["description"] or "",
                    p["stargazerCount"],
                    (p.get("primaryLanguage") or {}).get("name", ""),
                )
                for p in pins[:4]
            ]
            days = [
                (day["date"], int(day["contributionCount"]))
                for w in cc["contributionCalendar"]["weeks"]
                for day in w["contributionDays"]
            ]
            d["city_days"] = days
            d["weeks"] = [[x["contributionCount"] for x in w["contributionDays"]] for w in cc["contributionCalendar"]["weeks"]][-26:]
            d["year"] = cc["contributionCalendar"]["totalContributions"]
            d["best"], d["cur"] = streaks(days)
    # Public recent commit/push stream (works without token)
    events = http_json(f"https://api.github.com/users/{USER}/events/public?per_page=20")
    if isinstance(events, list):
        log = []
        for ev in events:
            if ev.get("type") == "PushEvent":
                rname = ev.get("repo", {}).get("name", "").split("/")[-1]
                commits = (ev.get("payload") or {}).get("commits") or []
                if commits:
                    msg = commits[0].get("message", "").splitlines()[0]
                    log.append(f"{rname}: {msg}")
                elif rname:
                    log.append(f"{rname}: pushed commits")
            if len(log) >= 6:
                break
        if log:
            d["log"] = log
    return d


def fetch_weather(fetch_live=True):
    if not fetch_live:
        return (True, "clear")
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={LAT}&longitude={LON}&current=weather_code,is_day"
    )
    data = http_json(url, timeout=4)
    if not data or "current" not in data:
        return (True, "clear")
    cur = data["current"]
    code = int(cur.get("weather_code", 0))
    is_day = bool(cur.get("is_day", 1))
    if code >= 51:
        return (is_day, "rain")
    if code >= 2:
        return (is_day, "cloud")
    return (is_day, "clear")


def sun_state(now=None, force_period=None):
    tz = dt.timezone(dt.timedelta(minutes=TZ_OFFSET_MIN))
    now = now or dt.datetime.now(tz)
    hour = now.hour + now.minute / 60.0
    if force_period == "day":
        hour = 13.5
    elif force_period == "night":
        hour = 22.0
    # Simple solar elevation approximation (6:00 sunrise, 18:00 sunset)
    el = math.sin((hour - 6.0) / 12.0 * math.pi) * 35.0
    up = el > 0
    frac = max(0.0, min(1.0, ((hour - 6.0) / 12.0) if up else (((hour + 6.0) % 24.0) / 12.0)))
    name = "DAY" if el > 8 else ("DUSK" if el > -4 else "NIGHT")
    return dict(now=now, el=el, up=up, frac=frac, moon=0.25, name=name)


def synth_days(seed=17, total=531, best_hint=19):
    rng = random.Random(seed)
    days = []
    start = dt.date(2026, 1, 1)
    active = set()
    # Embed a realistic streak run
    streak_start = 240
    for offset in range(best_hint):
        active.add(streak_start + offset)
    while len(active) < 116:
        idx = rng.randrange(0, 364)
        # Slightly denser in recent months
        if idx > 150 or rng.random() < 0.45:
            active.add(idx)
    remaining = total - len(active)
    counts = {i: 1 for i in active}
    active_list = list(active)
    while remaining > 0:
        pick = rng.choice(active_list)
        bump = min(remaining, rng.choice([1, 1, 2, 3, 4]))
        counts[pick] += bump
        remaining -= bump
    for i in range(364):
        days.append(((start + dt.timedelta(days=i)).isoformat(), counts.get(i, 0)))
    return days


def avatar_image(x, y, size):
    if TOKEN or os.environ.get("EMBED_AVATAR", "0") == "1":
        try:
            url = f"https://github.com/{USER}.png?size={size * 2}"
            req = urllib.request.Request(url, headers={"User-Agent": "pixel-studio-readme"})
            with urllib.request.urlopen(req, timeout=4) as resp:
                b64 = base64.b64encode(resp.read()).decode("ascii")
            return f'<image x="{x}" y="{y}" width="{size}" height="{size}" href="data:image/png;base64,{b64}"/>'
        except Exception:
            pass
    return identicon(USER, x + 6, y + 6, max(10, (size - 12) // 5), "TypeScript")


# ── Section Renderers ────────────────────────────────────────────────────────
def section_room(d, weather_data=(True, "clear"), force_period=None):
    _, wx = weather_data
    sun = sun_state(force_period=force_period)
    day = sun["el"] > 0
    ms = sun["now"].minute * 60 + sun["now"].second
    hs = (sun["now"].hour % 12) * 3600 + ms
    sky = blend(SKY_STOPS, sun["el"])
    B = []

    # Striped navy-indigo wallpaper
    B.append(R(0, 0, 900, 420, "#151c2e"))
    for x in range(0, 900, 36):
        B.append(R(x, 0, 16, 326, "#1b243c"))

    # Window showing live sky / weather
    B += [
        R(62, 34, 214, 164, "#0b0f1c"),
        R(70, 42, 198, 148, sky),
        '<clipPath id="win"><rect x="70" y="42" width="198" height="148"/></clipPath><g clip-path="url(#win)">',
    ]
    if wx != "rain" and not day:
        for i, (sx, sy) in enumerate(
            [(94, 68), (128, 106), (228, 76), (108, 158), (214, 148), (182, 58), (84, 128), (248, 118)]
        ):
            B.append(
                R(
                    sx,
                    sy,
                    3,
                    3,
                    "#e6edf3",
                    f'class="tw" style="animation-delay:{i * 0.45:.2f}s;animation-duration:{2 + i % 3}s"',
                )
            )
    if wx == "clear":
        if day:
            B.append(
                f'<g class="pl">{R(210, 58, 28, 28, "#ffd84a")}{R(216, 52, 16, 6, "#ffd84a")}'
                f'{R(216, 86, 16, 6, "#ffd84a")}{R(204, 64, 6, 16, "#ffd84a")}{R(238, 64, 6, 16, "#ffd84a")}</g>'
            )
        else:
            B.append(moon_pixels(222, 74, sun["moon"], 3))
    cc = "#dbe7f5" if day else "#8a96ad"
    if wx in ("cloud", "rain") or day:
        clouds = [(100, 128, 18)] if (day and wx == "clear") else [(146, 70, 16), (98, 126, 22), (188, 100, 19)]
        for k, (cx, cy, dur) in enumerate(clouds):
            B.append(
                f'<g class="cl" style="animation-duration:{dur}s;animation-delay:-{k * 5}s">'
                f"{R(cx, cy, 52, 12, cc)}{R(cx + 10, cy - 10, 30, 10, cc)}</g>"
            )
    if wx == "rain":
        for i in range(18):
            B.append(
                R(
                    80 + i * 10,
                    48,
                    2,
                    10,
                    "#7fb2ff",
                    f'class="rn" style="animation-delay:-{(i * 0.37) % 1.1:.2f}s;animation-duration:{0.9 + (i % 3) * 0.2:.1f}s"',
                )
            )
    B += ["</g>", R(166, 42, 6, 148, "#0b0f1c"), R(70, 112, 198, 6, "#0b0f1c"), R(54, 198, 230, 10, "#6b4a30")]

    # Wall nameplate
    B += [
        R(296, 22, 308, 54, "#f3ead0"),
        R(300, 26, 300, 46, "none", 'stroke="#3b2f1e" stroke-width="3"'),
        f'<text x="450" y="60" text-anchor="middle" font-family="{FONT}" font-weight="bold" font-size="30" letter-spacing="4" fill="#2c2114">{esc(NAME.upper())}</text>',
    ]

    # Analog wall clock
    B += [
        '<circle cx="780" cy="58" r="26" fill="#f3ead0" stroke="#3b2f1e" stroke-width="4"/>',
        f'<line x1="780" y1="58" x2="780" y2="42" stroke="#3b2f1e" stroke-width="4" class="sp sph" style="transform-origin:780px 58px;animation-delay:-{hs}s"/>',
        f'<line x1="780" y1="58" x2="780" y2="36" stroke="#3b2f1e" stroke-width="3" class="sp" style="transform-origin:780px 58px;animation-delay:-{ms}s"/>',
        '<circle cx="780" cy="58" r="3" fill="#d9622b"/>',
    ]

    # Language-colored bookshelves
    langs = d["langs"]
    for row, (sy, grp) in enumerate([(150, langs[:6]), (240, langs[6:12])]):
        B.append(R(642, sy, 218, 8, "#6b4a30"))
        bx = 654
        for i, lang in enumerate(grp):
            hh = 42 + (i * 13) % 24
            col = LANG_COLORS.get(lang, "#58a6ff")
            B += [
                R(bx, sy - hh, 22, hh, col),
                R(bx, sy - hh, 22, 4, "#ffffff", 'opacity="0.25"'),
                R(bx + 4, sy - hh + 12, 14, 3, "#000000", 'opacity="0.28"'),
            ]
            bx += 28

    # Wooden desk
    B += [
        R(248, 262, 404, 14, "#7a5230"),
        R(248, 276, 404, 6, "#5d3f26"),
        R(264, 282, 14, 48, "#5d3f26"),
        R(622, 282, 14, 48, "#5d3f26"),
    ]

    # Office chair silhouette behind desk edge
    B += [
        R(418, 282, 64, 10, "#2f3747", 'rx="2"'),
        R(446, 292, 8, 28, "#232a36"),
        R(422, 318, 56, 6, "#232a36"),
    ]

    # Desk lamp + soft light cone
    B += [
        R(258, 252, 32, 10, "#5d3f26"),
        R(271, 148, 6, 104, "#2a2f3d"),
        '<polygon points="240,148 318,148 298,108 260,108" fill="#e8c53a"/>',
        '<polygon points="240,148 318,148 352,262 208,262" fill="#e8c53a" opacity="0.06" class="fl"/>',
    ]

    # Monitor + scrolling git log
    B += [
        R(325, 96, 250, 150, "#3b4252"),
        R(333, 104, 234, 134, "#0b1020"),
        R(435, 246, 30, 16, "#3b4252"),
        R(410, 258, 80, 6, "#3b4252"),
    ]

    # Compact RGB gaming PC tower (Guneshbari touch)
    B += [
        R(590, 174, 48, 86, "#202938", 'rx="3" stroke="#65758b" stroke-width="2"'),
        R(595, 179, 38, 76, "#101722"),
        '<circle cx="614" cy="198" r="13" fill="#1b2635" stroke="#4dd7ff" stroke-width="2"/>',
        '<g transform="translate(614 198)"><g class="pc-fan">'
        '<rect x="-11" y="-11" width="22" height="22" fill="none"/>'
        '<path d="M0 -2 C-1 -5 0 -10 3 -10 C6 -9 5 -5 2 0 C5 -1 10 0 10 3 C9 6 5 5 0 2 C1 5 0 10 -3 10 C-6 9 -5 5 -2 0 C-5 1 -10 0 -10 -3 C-9 -6 -5 -5 0 -2Z" fill="#75dfff"/>'
        '</g><circle r="3" fill="#dce8f4"/></g>',
        '<circle cx="614" cy="231" r="13" fill="#1b2635" stroke="#b16cff" stroke-width="2"/>',
        '<g transform="translate(614 231)"><g class="pc-fan">'
        '<rect x="-11" y="-11" width="22" height="22" fill="none"/>'
        '<path d="M0 -2 C-1 -5 0 -10 3 -10 C6 -9 5 -5 2 0 C5 -1 10 0 10 3 C9 6 5 5 0 2 C1 5 0 10 -3 10 C-6 9 -5 5 -2 0 C-5 1 -10 0 -10 -3 C-9 -6 -5 -5 0 -2Z" fill="#c6a0ff"/>'
        '</g><circle r="3" fill="#dce8f4"/></g>',
        '<circle cx="629" cy="182" r="2" fill="#3ddc84"/>',
    ]

    # Steaming coffee mug + headphones
    B += [
        R(526, 248, 22, 12, "#d7e0e8", 'stroke="#526174" stroke-width="2"'),
        '<ellipse cx="537" cy="248" rx="11" ry="3" fill="#6b422c"/>',
        '<path d="M548 250 Q559 248 555 256 Q553 260 548 258" fill="none" stroke="#d7e0e8" stroke-width="4"/>',
        '<path d="M532 243 Q527 237 533 232 M541 243 Q547 236 541 230" fill="none" stroke="#c5d3df" stroke-width="2" stroke-linecap="square" class="st"/>',
        '<path d="M565 248 V245 Q565 233 578 233 Q591 233 591 245 V248" fill="none" stroke="#252d3a" stroke-width="6"/>',
        R(561, 246, 8, 14, "#3b4252", 'stroke="#65758b" stroke-width="1"'),
        R(587, 246, 8, 14, "#3b4252", 'stroke="#65758b" stroke-width="1"'),
        R(563, 250, 4, 7, "#58a6ff"),
        R(589, 250, 4, 7, "#b16cff"),
    ]

    log = list(d["log"][:6]) or ["No recent commits found"]
    while len(log) < 6:
        log += log
    log = log[:6]
    line_h = 13
    loop_h = len(log) * line_h
    css = f"""
@keyframes scroll{{to{{transform:translateY(-{loop_h}px)}}}}
.sc{{animation:scroll {len(log) * 2.3}s linear infinite}}
.pc-fan{{animation:spin 2.6s linear infinite;transform-box:fill-box;transform-origin:50% 50%}}
@keyframes cat-patrol{{0%,58%,100%{{transform:translateX(0)}}68%{{transform:translateX(12px)}}78%,88%{{transform:translateX(28px)}}96%{{transform:translateX(12px)}}}}
@keyframes cat-sleep{{0%,100%{{transform:scaleY(1)}}50%{{transform:scaleY(.94)}}}}
@keyframes cat-tail{{0%,100%{{transform:rotate(-3deg)}}50%{{transform:rotate(5deg)}}}}
.cat-walk{{animation:cat-patrol 16s ease-in-out infinite}}
.cat-snooze{{animation:cat-sleep 3.2s ease-in-out infinite;transform-box:fill-box;transform-origin:center bottom}}
.cat-tail{{animation:cat-tail 3.6s ease-in-out infinite;transform-box:fill-box;transform-origin:100% 100%}}
"""
    B += [
        '<clipPath id="scr"><rect x="339" y="132" width="222" height="88"/></clipPath>',
        f'<text x="345" y="121" font-family="{FONT}" font-size="10" fill="#ffffff">$ git log --oneline</text>',
        '<g clip-path="url(#scr)"><g class="sc">',
    ]
    for off in (0, loop_h):
        for i, line in enumerate(log):
            B.append(
                f'<text x="345" y="{143 + off + i * line_h}" font-family="{FONT}" font-size="10" fill="#3ddc84">{esc(line[:33])}</text>'
            )
    B += ["</g></g>"]

    # Wooden floorboards
    B += [R(0, 320, 900, 12, "#6b4a30"), R(0, 332, 900, 88, "#4c3222")]
    for y in range(344, 420, 22):
        B.append(R(0, y, 900, 2, "#3a2519"))
    for x in range(40, 900, 110):
        B.append(R(x, 332, 2, 88, "#3a2519"))

    # Potted swaying plant
    B += [
        R(150, 280, 44, 50, "#b5603c"),
        R(146, 276, 52, 8, "#c97246"),
        '<g class="sw" style="transform-origin:172px 278px">',
        R(168, 214, 8, 62, "#2f9e4f"),
        R(130, 230, 40, 10, "#3dbd6a"),
        R(176, 246, 40, 10, "#3dbd6a"),
        R(140, 258, 30, 8, "#2f9e4f"),
        R(160, 202, 24, 12, "#3dbd6a"),
        "</g>",
    ]

    # Cat: patrols during daytime, sleeps with floating Zs at night
    if day:
        B += [
            '<g class="cat-walk">',
            '<g class="cat-tail">', R(664, 293, 18, 6, "#d9822b"), R(660, 286, 8, 8, "#d9822b"), "</g>",
            R(680, 290, 56, 24, "#d9822b"),
            R(726, 280, 24, 24, "#d9822b"),
            R(728, 274, 8, 8, "#d9822b"),
            R(742, 274, 8, 8, "#d9822b"),
            R(744, 288, 3, 3, "#30251f"),
            R(750, 295, 5, 2, "#f0b070"),
            R(688, 310, 8, 10, "#d9822b"),
            R(726, 310, 8, 10, "#f0b070"),
            "</g>",
        ]
    else:
        B += [
            '<g class="cat-snooze">',
            R(758, 296, 62, 22, "#d9822b"),
            R(772, 290, 44, 18, "#e08b35"),
            R(806, 282, 24, 24, "#d9822b"),
            R(806, 276, 8, 8, "#d9822b"),
            R(822, 276, 8, 8, "#d9822b"),
            R(812, 292, 3, 3, "#30251f"),
            R(818, 298, 5, 2, "#f0b070"),
            '<path d="M762 307 Q744 304 752 292 Q758 286 764 294" fill="none" stroke="#d9822b" stroke-width="7" stroke-linecap="square"/>',
            "</g>",
        ]
        for k in range(3):
            B.append(
                f'<text x="{842 + k * 7}" y="{292 - k * 12}" font-family="{FONT}" font-size="{14 + k * 2}" fill="#8a96ad" class="zz" style="animation-delay:{k}s">z</text>'
            )

    return svg(900, 420, "".join(B), css)


def section_about(d, theme="dark"):
    t = THEMES.get(theme, THEMES["dark"])
    B = [
        R(0, 0, 900, 152, t["card"], 'rx="12"'),
        f'<rect x="1" y="1" width="898" height="150" rx="12" fill="none" stroke="{t["line"]}" stroke-width="2"/>',
        f'<text x="32" y="40" font-family="{FONT}" font-size="14" fill="{t["green"]}">&gt; ABOUT</text>',
        f'<text x="32" y="78" font-family="{FONT}" font-size="28" font-weight="bold" fill="{t["text"]}">{esc(NAME)}</text>',
        f'<text x="32" y="108" font-family="{FONT}" font-size="15" fill="{t["text"]}">{esc(STATUS)}</text>',
        f'<text x="32" y="132" font-family="{FONT}" font-size="12" fill="{t["muted"]}">{esc(CITY)} · {d["followers"]} followers · {d["repos"]} repositories · ★ {d["stars"]} stars</text>',
        R(778, 28, 92, 92, t["text"], 'rx="4"'),
        R(782, 32, 84, 84, "#0b0f1c"),
        avatar_image(784, 34, 80),
        R(777, 27, 94, 94, "none", f'stroke="{t["green"]}" stroke-width="2" rx="4" class="pl"'),
    ]
    return svg(900, 152, "".join(B))


def section_hud(d, theme="dark"):
    t = THEMES.get(theme, THEMES["dark"])
    B = [
        R(0, 0, 900, 86, t["card"], 'rx="10"'),
        f'<rect x="1" y="1" width="898" height="84" rx="10" fill="none" stroke="{t["line"]}" stroke-width="2"/>',
    ]
    metrics = [
        (f'{d["commits"]:,}', "COMMITS"),
        (f'{d["prs"]:,}', "PULL REQS"),
        (f'{d["stars"]:,}', "STARS"),
        (f'{d["best"]}D', "BEST STREAK"),
    ]
    for i, (value, label) in enumerate(metrics):
        x = 34 + i * 218
        B += [
            pixel_text(value, x, 16, 4, t["text"]),
            f'<text x="{x}" y="73" font-family="{FONT}" font-size="12" fill="{t["muted"]}" letter-spacing="1.5">{label}</text>',
        ]
    return svg(900, 86, "".join(B))


def section_header(title, theme="dark"):
    t = THEMES.get(theme, THEMES["dark"])
    label = f"&gt; {esc(title.upper())}"
    line_x = max(185, 50 + len(title) * 18)
    return svg(
        900,
        44,
        f'<text x="8" y="30" font-family="{FONT}" font-size="22" font-weight="bold" fill="{t["green"]}">{label}</text>'
        f'<line x1="{line_x}" y1="22" x2="896" y2="22" stroke="{t["green"]}" stroke-width="2" stroke-dasharray="4 6" opacity="0.55" class="dh"/>',
    )


def section_card(d, idx=0, theme="dark"):
    t = THEMES.get(theme, THEMES["dark"])
    name, desc, stars, lang = d["pinned"][idx % len(d["pinned"])]
    lines = textwrap.wrap(desc, 37)
    if len(lines) > 3:
        lines = lines[:3]
        lines[2] = lines[2][:34].rstrip() + "…"
    title_size = 12.5 if len(name) > 28 else 15
    B = [
        R(0, 0, 440, 134, t["card"], 'rx="10"'),
        f'<rect x="1" y="1" width="438" height="132" rx="10" fill="none" stroke="{t["line"]}" stroke-width="2"/>',
        f'<g class="fy" style="animation-delay:-{idx * 0.65:.2f}s">',
        identicon(name, 20, 22, 12, lang),
        "</g>",
        R(32, 96, 36, 3, "#000000", 'class="shd"'),
        f'<text x="102" y="34" font-family="{FONT}" font-size="{title_size}" font-weight="bold" fill="{t["text"]}">{esc(name)}</text>',
    ]
    for j, ln in enumerate(lines):
        B.append(
            f'<text x="102" y="{56 + j * 16}" font-family="{FONT}" font-size="11.5" fill="{t["muted"]}">{esc(ln)}</text>'
        )
    B.append(f'<text x="102" y="118" font-family="{FONT}" font-size="13" fill="{t["green"]}">★ {stars}</text>')
    if lang:
        lang_x = min(326, max(220, 420 - int(len(lang) * 7.8)))
        B += [
            R(lang_x - 16, 108, 10, 10, LANG_COLORS.get(lang, t["muted"]), 'rx="2"'),
            f'<text x="{lang_x}" y="118" font-family="{FONT}" font-size="12" fill="{t["muted"]}">{esc(lang)}</text>',
        ]
    return svg(440, 134, "".join(B))


def section_activity(d, theme="dark"):
    t = THEMES.get(theme, THEMES["dark"])
    weeks = d["weeks"]
    if not weeks:
        days = d.get("city_days") or synth_days(total=d["year"], best_hint=d["best"])
        weeks = [[c for _, c in days[i : i + 7]] for i in range(0, 364, 7)][-26:]
    palette = (
        ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
        if theme == "dark"
        else ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]
    )
    lv = lambda c: palette[0 if c == 0 else 1 if c < 3 else 2 if c < 6 else 3 if c < 10 else 4]
    B = [
        R(0, 0, 900, 218, t["card"], 'rx="12"'),
        f'<rect x="1" y="1" width="898" height="216" rx="12" fill="none" stroke="{t["line"]}" stroke-width="2"/>',
        f'<text x="32" y="38" font-family="{FONT}" font-size="14" fill="{t["green"]}">&gt; ACTIVITY</text>',
    ]
    for wi, w in enumerate(weeks):
        for di, c in enumerate(w):
            B.append(
                R(
                    40 + wi * 18,
                    62 + di * 18,
                    14,
                    14,
                    lv(c),
                    f'rx="2" class="pl" style="animation-delay:{(wi * 0.12 + di * 0.04):.2f}s;animation-duration:4s"',
                )
            )
    stats_x = 708
    for i, (label, value) in enumerate(
        [
            ("CURRENT STREAK", f'{d["cur"]} days'),
            ("BEST STREAK", f'{d["best"]} days'),
            ("THIS YEAR", f'{d["year"]:,}'),
        ]
    ):
        y = 76 + i * 50
        B += [
            f'<text x="{stats_x}" y="{y}" text-anchor="middle" font-family="{FONT}" font-size="11" fill="{t["muted"]}" letter-spacing="1.2">{label}</text>',
            f'<text x="{stats_x}" y="{y + 24}" text-anchor="middle" font-family="{FONT}" font-size="19" font-weight="bold" fill="{t["text"]}">{value}</text>',
        ]
    return svg(900, 218, "".join(B))


def section_city(d, weather_data=(True, "clear"), force_period=None):
    days = d.get("city_days") or synth_days(total=d["year"], best_hint=d["best"])
    parsed = days[-364:]
    W, H, TOP = 900, 460, 174
    lit = sum(1 for _, c in parsed if c > 0)
    sun = sun_state(force_period=force_period)
    el = sun["el"]
    wx = weather_data[1]
    front = blend([(-6, "#202744"), (10, "#5e709b")], el)
    side = blend([(-6, "#151a2d"), (10, "#435175")], el)
    ox, oy = 400 + 420 * sun["frac"], 148 - 30 * math.sin(math.pi * sun["frac"])

    def iso(week, day, lift=0):
        return (110 + week * 13 - day * 8, TOP + week * 4.1 + day * 4.3 - lift)

    def poly(pts, fill):
        return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{fill}"/>'

    def box(w0, d0, w1, d1, h, top, f, sd, lift=0):
        a, b, c, e = (w0, d0), (w1, d0), (w1, d1), (w0, d1)
        up = lambda q: iso(*q, lift=lift + h)
        dn = lambda q: iso(*q, lift=lift)
        return (
            poly([up(e), up(c), dn(c), dn(e)], f)
            + poly([up(c), up(b), dn(b), dn(c)], sd)
            + poly([up(a), up(b), up(c), up(e)], top)
        )

    B = ['<clipPath id="cc"><rect width="900" height="460" rx="12"/></clipPath><g clip-path="url(#cc)">', R(0, 0, W, H, blend(SKY_STOPS, el))]

    rng = random.Random(5)
    if el < -4 and wx != "rain":
        for i in range(32):
            sx, sy = rng.randrange(20, 880), rng.randrange(102, 175)
            B.append(R(sx, sy, 2, 2, "#e6edf3", f'class="tw" style="animation-delay:-{(i * 0.37) % 4:.2f}s"'))
        for i in range(min(d["stars"], 24)):
            sx, sy = rng.randrange(30, 870), rng.randrange(104, 170)
            B.append(f'<g class="tw" style="animation-delay:-{i * 0.6:.1f}s">{R(sx, sy - 3, 2, 8, "#ffd84a")}{R(sx - 3, sy, 8, 2, "#ffd84a")}</g>')

    if sun["up"]:
        B.append(
            f'<g transform="translate({ox:.0f},{oy:.0f})">'
            + R(-14, -14, 28, 28, "#ffd84a")
            + R(-8, -20, 16, 6, "#ffd84a")
            + R(-8, 14, 16, 6, "#ffd84a")
            + R(-20, -8, 6, 16, "#ffd84a")
            + R(14, -8, 6, 16, "#ffd84a")
            + "</g>"
        )
    else:
        B.append(moon_pixels(round(ox), round(oy), sun["moon"], 3))

    # Island slab & road
    B.append(box(-1, -0.6, 53, 10, 12, "#161d29", "#2b3245", "#222839", lift=-12))
    B.append(poly([iso(-1, 7.6), iso(53, 7.6), iso(53, 9.6), iso(-1, 9.6)], "#2a3142"))
    (x1, y1), (x2, y2) = iso(-1, 8.6), iso(53, 8.6)
    B.append(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="#aab4c8" stroke-width="1.2" stroke-dasharray="7 9" fill="none" class="dh"/>')

    # Towers
    cells = sorted(((i // 7, i % 7, c) for i, (_, c) in enumerate(parsed)), key=lambda t: iso(t[0], t[1])[1])
    for week, day_i, count in cells:
        if count:
            h = 4 + min(count, 14) * 4.5
            roof = ["#1f9d4c", "#2fc45c", "#52e07c", "#b4ffd0"][0 if count < 3 else 1 if count < 6 else 2 if count < 10 else 3]
            B.append(box(week, day_i, week + 0.8, day_i + 0.8, h, roof, front, side))
            if count >= 8:
                bx, by = iso(week + 0.4, day_i + 0.4, h)
                B.append(R(round(bx, 1), round(by - 6, 1), 1.6, 6, "#aab4c8") + R(round(bx - 0.7, 1), round(by - 9, 1), 3, 3, "#ff5d5d", 'class="bk"'))
        else:
            B.append(poly([iso(week, day_i), iso(week + 0.8, day_i), iso(week + 0.8, day_i + 0.8), iso(week, day_i + 0.8)], "#2a3344"))

    # Animated cars
    dx, dy = 54 * 13, 54 * 4.1
    for i, col in enumerate(["#d9622b", "#3ddc84", "#58a6ff", "#e8c53a"]):
        lane, way = (7.8, "normal") if i % 2 == 0 else (8.9, "reverse")
        B.append(
            f'<g style="animation:drive {13 + i * 3}s linear -{i * 4.3:.1f}s infinite {way}">'
            + box(-1, lane, -0.1, lane + 0.6, 5, col, col, "#1b2033", lift=2)
            + "</g>"
        )

    # Header bar
    B += [
        R(0, 0, W, 92, "#111820"),
        R(0, 91, W, 2, "#263241"),
        f'<text x="24" y="23" font-family="{FONT}" font-size="14" fill="#3ddc84">&gt; CONTRIBUTION CITY</text>',
        f'<text x="876" y="23" text-anchor="end" font-family="{FONT}" font-size="12" fill="#8b949e">{esc(CITY.upper())} {sun["now"]:%H:%M} · {sun["name"]}</text>',
    ]
    for i, (value, label) in enumerate(
        [(f'{d["year"]:,}', "CONTRIBUTIONS"), (f'{d["prs"]:,}', "PULL REQS"), (f'{d["stars"]:,}', "STARS"), (f'{d["best"]}D', "BEST STREAK")]
    ):
        x = 24 + i * 222
        B += [pixel_text(value, x, 38, 3, "#e6edf3"), f'<text x="{x}" y="77" font-family="{FONT}" font-size="11" fill="#8b949e" letter-spacing="1">{label}</text>']
    B += [
        R(16, 420, 152, 24, "#111820", 'rx="6"'),
        f'<text x="28" y="436" font-family="{FONT}" font-size="11" fill="#e6edf3">{lit} NIGHTS LIT</text>',
        "</g>",
    ]
    css = f"@keyframes drive{{0%{{transform:translate(0,0);opacity:0}}6%,92%{{opacity:1}}100%{{transform:translate({dx - 12}px,{dy - 4:.0f}px);opacity:0}}}}"
    return svg(W, H, "".join(B), css)


def render(q):
    sec = q.get("section", "room")
    theme = q.get("mode", "dark")
    period = q.get("period")
    fetch_live = q.get("live", "1") != "0"
    d = dict(FALLBACK)
    if sec == "header":
        return section_header(q.get("title", "Projects"), theme)
    if sec == "room":
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_wx = pool.submit(fetch_weather, fetch_live)
            f_gh = pool.submit(load_github_data, d, fetch_live)
            wx, d = f_wx.result(), f_gh.result()
        return section_room(d, wx, period)
    if sec == "city":
        wx = fetch_weather(fetch_live)
        load_github_data(d, fetch_live)
        return section_city(d, wx, period)
    load_github_data(d, fetch_live)
    if sec == "about":
        return section_about(d, theme)
    if sec == "hud":
        return section_hud(d, theme)
    if sec == "card":
        return section_card(d, int(q.get("i", 0)), theme)
    if sec == "activity":
        return section_activity(d, theme)
    raise ValueError(f"Unknown section: {sec}")


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        try:
            body = render(q).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
            self.send_header("Cache-Control", "s-maxage=300, stale-while-revalidate=600")
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(str(e).encode("utf-8"))


def export_static(out_dir, fetch_live=True, period=None):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    d = load_github_data(dict(FALLBACK), fetch_live)
    wx = fetch_weather(fetch_live)
    jobs = {
        "room.svg": section_room(d, wx, period),
        "room-night.svg": section_room(d, wx, "night"),
        "about.svg": section_about(d, "dark"),
        "hud.svg": section_hud(d, "dark"),
        "header-projects.svg": section_header("Projects", "dark"),
        "card-0.svg": section_card(d, 0, "dark"),
        "card-1.svg": section_card(d, 1, "dark"),
        "card-2.svg": section_card(d, 2, "dark"),
        "card-3.svg": section_card(d, 3, "dark"),
        "activity.svg": section_activity(d, "dark"),
        "city.svg": section_city(d, wx, period),
        "header-connect.svg": section_header("Connect", "dark"),
    }
    for fname, content in jobs.items():
        (out / fname).write_text(content, encoding="utf-8")
    print(f"Exported {len(jobs)} SVGs to {out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Generate Pixel Studio profile SVGs.")
    p.add_argument("--out", default="assets", help="Output directory for static SVGs")
    p.add_argument("--offline", action="store_true", help="Skip live API calls and use fallback data")
    p.add_argument("--period", choices=["day", "night"], default=None, help="Force day or night sky")
    args = p.parse_args()
    export_static(args.out, fetch_live=not args.offline, period=args.period)
