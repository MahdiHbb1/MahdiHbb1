#!/usr/bin/env python3
"""Generate self-contained Brushed Silver Monochrome SVGs for MahdiHbb1 profile README.

Typography: Unified IBM Plex Sans + IBM Plex Mono (SIL-OFL Latin WOFF2 embedded).
Strict size scale: 12 / 14 / 20 / 24 / 34 / 56 px (zero sub-12px text).
Zero third-party Python dependencies (standard library only).
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import math
import os
import urllib.request
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "profile.json"
FONT_DIR = ROOT / "assets" / "fonts"
OUT_DIR = ROOT / "assets" / "generated"
EXPORT_DIR = ROOT / "assets" / "exports"

USER_AGENT = "MahdiHbb1-Profile-Generator/2.0"

SANS = "'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
MONO = "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# W3C WCAG AA/AAA calibrated Brushed Silver & Pure Monochrome palettes
THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "cardTop": "#151921",
        "cardBot": "#0f1218",
        "well": "#0b0d12",
        "border": "#252b36",
        "specEdgeA": "#252b36",
        "specEdgeB": "#c8d1df",
        "specMidOp": "0.68",
        "specEndOp": "0.28",
        "foilA": "#ffffff",
        "foilB": "#a9b3c4",
        "foilC": "#e8edf5",
        "text": "#eef1f6",
        "muted": "#a5aebd",
        "micro": "#858f9f",
        "cubeTop": ["#1b2029", "#3b4352", "#6b7689", "#abb5c6", "#f0f4fa"],
        "cubeLeft": ["#151921", "#2d3440", "#535c6b", "#8791a1", "#c7cfdc"],
        "cubeRight": ["#101319", "#212630", "#3d4452", "#667080", "#9da6b5"],
        "heat": ["#1a1e26", "#38404d", "#687385", "#a8b2c2", "#eef2f7"],
        "langs": ["#e6ebf2", "#a3adbc", "#646e7f", "#353c48"],
    },
    "light": {
        "cardTop": "#fcfcfd",
        "cardBot": "#f3f5f8",
        "well": "#e8ecf2",
        "border": "#cfd5df",
        "specEdgeA": "#cfd5df",
        "specEdgeB": "#ffffff",
        "specMidOp": "0.95",
        "specEndOp": "0.55",
        "foilA": "#161a22",
        "foilB": "#535d70",
        "foilC": "#11141a",
        "text": "#11151c",
        "muted": "#485160",
        "micro": "#5b6575",
        "cubeTop": ["#e5e9f0", "#c3cbd6", "#8892a3", "#4c5666", "#161a22"],
        "cubeLeft": ["#d1d7e2", "#aeb7c4", "#717b8c", "#3b4352", "#0d1016"],
        "cubeRight": ["#bcc4d1", "#97a1b0", "#596273", "#2a303b", "#05070a"],
        "heat": ["#e4e8ef", "#c2c9d4", "#8791a1", "#4b5463", "#151921"],
        "langs": ["#171b24", "#515b6b", "#8e98a8", "#cad0db"],
    },
}

FONT_SPECS = {
    "sans": ("IBM Plex Sans", "normal", "400 700", "ibm-plex-sans-latin.woff2"),
    "mono": ("IBM Plex Mono", "normal", "400", "ibm-plex-mono-400.woff2"),
    "mono_m": ("IBM Plex Mono", "normal", "500", "ibm-plex-mono-500.woff2"),
}


def x(s: Any) -> str:
    return escape(str(s), {'"': "&quot;", "'": "&#39;"})


def load_font_b64() -> dict[str, str]:
    cache: dict[str, str] = {}
    for key, (_, _, _, fname) in FONT_SPECS.items():
        path = FONT_DIR / fname
        if path.exists():
            cache[key] = base64.b64encode(path.read_bytes()).decode("ascii")
    return cache


def font_style_block(fonts: dict[str, str], used_keys: list[str], extra_css: str = "") -> str:
    rules = []
    for k in used_keys:
        if k not in fonts:
            continue
        family, style, weight, _ = FONT_SPECS[k]
        rules.append(
            f"@font-face{{font-family:'{family}';font-style:{style};"
            f"font-weight:{weight};font-display:block;"
            f"src:url('data:font/woff2;base64,{fonts[k]}') format('woff2');}}"
        )
    if extra_css:
        rules.append(extra_css)
    if not rules:
        return ""
    return f"<style>{''.join(rules)}</style>"


def svg_defs(t: dict[str, Any], key: str) -> str:
    return (
        "<defs>"
        f'<linearGradient id="surf-{key}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{t["cardTop"]}"/>'
        f'<stop offset="100%" stop-color="{t["cardBot"]}"/>'
        "</linearGradient>"
        f'<linearGradient id="spec-{key}" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{t["specEdgeA"]}" stop-opacity="0"/>'
        f'<stop offset="28%" stop-color="{t["specEdgeB"]}" stop-opacity="{t["specMidOp"]}"/>'
        f'<stop offset="72%" stop-color="{t["specEdgeB"]}" stop-opacity="{t["specEndOp"]}"/>'
        f'<stop offset="100%" stop-color="{t["specEdgeA"]}" stop-opacity="0"/>'
        "</linearGradient>"
        f'<linearGradient id="foil-{key}" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="{t["foilA"]}"/>'
        f'<stop offset="48%" stop-color="{t["foilB"]}"/>'
        f'<stop offset="100%" stop-color="{t["foilC"]}"/>'
        "</linearGradient>"
        "</defs>"
    )


def http_json(url: str, method: str = "GET", headers: dict[str, str] | None = None, body: bytes | None = None) -> Any:
    hdrs = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_streaks(days: list[dict[str, Any]]) -> tuple[int, int, int, int, str]:
    active_days = 0
    best_streak = 0
    run = 0
    busiest_count = 0
    busiest_date = ""

    for d in days:
        cnt = int(d.get("contributionCount", 0))
        date_str = str(d.get("date", ""))
        if cnt > 0:
            active_days += 1
            run += 1
            if run > best_streak:
                best_streak = run
        else:
            run = 0
        if cnt > busiest_count:
            busiest_count = cnt
            busiest_date = date_str

    current_streak = 0
    idx = len(days) - 1
    if idx >= 0 and int(days[idx].get("contributionCount", 0)) == 0:
        idx -= 1
    while idx >= 0 and int(days[idx].get("contributionCount", 0)) > 0:
        current_streak += 1
        idx -= 1

    return active_days, current_streak, best_streak, busiest_count, busiest_date


def group_languages_from_bytes(edges_list: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], str]:
    totals: dict[str, int] = {}
    for repo in edges_list:
        langs = (repo.get("languages") or {}).get("edges") or []
        for edge in langs:
            name = (edge.get("node") or {}).get("name")
            size = int(edge.get("size") or 0)
            if not name or size <= 0:
                continue
            totals[name] = totals.get(name, 0) + size

    if not totals:
        return [], "BYTE-EXACT"

    grouped: dict[str, int] = {}
    for name, size in totals.items():
        if name in ("Python", "Jupyter Notebook"):
            key = "Python & Notebooks"
        elif name in ("TypeScript", "JavaScript"):
            key = "TypeScript & JS"
        elif name in ("Go", "PHP", "C", "C++"):
            key = "Systems (Go, PHP, C++)"
        else:
            key = "Web & Markup"
        grouped[key] = grouped.get(key, 0) + size

    grand = sum(grouped.values())
    ranked = sorted(grouped.items(), key=lambda kv: kv[1], reverse=True)
    out = []
    for label, sz in ranked:
        pct = round((sz / grand) * 100.0, 1)
        out.append({"name": label, "note": f"{pct:.1f}%", "pct": pct})
    return out, "BYTE-EXACT"


def group_languages_from_repos(repos: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], str]:
    non_fork = [r for r in repos if not r.get("fork")]
    buckets: dict[str, int] = {}
    coded = 0
    for r in non_fork:
        lang = r.get("language")
        if not lang:
            continue
        coded += 1
        if lang in ("Python", "Jupyter Notebook"):
            key = "Python & Notebooks"
        elif lang in ("JavaScript", "TypeScript"):
            key = "TypeScript & JS"
        elif lang in ("Go", "PHP"):
            key = "Go & PHP"
        else:
            key = "Web & Markup"
        buckets[key] = buckets.get(key, 0) + 1

    if coded == 0:
        return [], "NO DATA"

    ranked = sorted(buckets.items(), key=lambda kv: kv[1], reverse=True)
    out = []
    for label, cnt in ranked:
        pct = round((cnt / coded) * 100.0, 1)
        out.append({"name": label, "note": f"{cnt} · {pct:.1f}%", "pct": pct})
    return out, f"{coded} REPOS"


def fetch_profile_data(cfg: dict[str, Any]) -> dict[str, Any]:
    username = cfg["username"]
    token = os.environ.get("GH_STATS_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""

    data: dict[str, Any] = {
        "source": "fallback",
        "public_repos": cfg.get("fallback_public_repos", 28),
        "live_deployed_apps": cfg.get("live_deployed_apps", 6),
        "ctf_count": len(cfg.get("ctf_record", [])),
        "has_contributions": False,
        "total_contributions": None,
        "commits_12m": None,
        "prs_and_reviews": None,
        "active_days": None,
        "current_streak": None,
        "best_streak": None,
        "busiest_count": None,
        "busiest_date": "",
        "weeks": [],
        "days": [],
        "langs": [
            {"name": "Python & Notebooks", "note": "9 · 37.5%", "pct": 37.5},
            {"name": "TypeScript & JS", "note": "8 · 33.3%", "pct": 33.3},
            {"name": "Web & Markup", "note": "5 · 20.8%", "pct": 20.8},
            {"name": "Go & PHP", "note": "2 · 8.3%", "pct": 8.3},
        ],
        "langs_subtitle": "24 REPOS",
        "langs_footnote": "Synced daily via GitHub GraphQL.",
        "latest_repo": "",
        "latest_pushed": "",
        "updated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d UTC"),
    }

    if token:
        query = """
        query($login: String!) {
          user(login: $login) {
            repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
              totalCount
              nodes {
                languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
                  edges {
                    size
                    node { name }
                  }
                }
              }
            }
            recentRepos: repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}, first: 5) {
              nodes {
                name
                pushedAt
              }
            }
            allPublicRepos: repositories(ownerAffiliations: OWNER, privacy: PUBLIC) {
              totalCount
            }
            contributionsCollection {
              totalCommitContributions
              totalPullRequestContributions
              totalPullRequestReviewContributions
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    contributionCount
                    date
                    weekday
                  }
                }
              }
            }
          }
        }
        """
        payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
        try:
            resp = http_json(
                "https://api.github.com/graphql",
                method="POST",
                headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
                body=payload,
            )
            user = (resp.get("data") or {}).get("user")
            if user:
                data["source"] = "graphql"
                data["public_repos"] = int(user["allPublicRepos"]["totalCount"])
                nodes = user["repositories"]["nodes"] or []
                langs, lsub = group_languages_from_bytes(nodes)
                if langs:
                    data["langs"] = langs
                    data["langs_subtitle"] = lsub
                    data["langs_footnote"] = "Byte-exact across public non-fork repos."

                cc = user["contributionsCollection"]
                cal = cc["contributionCalendar"]
                weeks = cal["weeks"] or []
                flat_days = [d for w in weeks for d in (w.get("contributionDays") or [])]
                active_d, cur_s, best_s, busy_c, busy_d = compute_streaks(flat_days)

                data["has_contributions"] = True
                data["total_contributions"] = int(cal["totalContributions"])
                data["commits_12m"] = int(cc["totalCommitContributions"])
                data["prs_and_reviews"] = int(cc["totalPullRequestContributions"]) + int(cc["totalPullRequestReviewContributions"])
                data["active_days"] = active_d
                data["current_streak"] = cur_s
                data["best_streak"] = best_s
                data["busiest_count"] = busy_c
                data["busiest_date"] = busy_d
                data["weeks"] = weeks
                data["days"] = flat_days
                recent = (user.get("recentRepos") or {}).get("nodes") or []
                for rr in recent:
                    rname = str(rr.get("name") or "")
                    rpushed = str(rr.get("pushedAt") or "")
                    if rname and rname.lower() != username.lower():
                        data["latest_repo"] = rname
                        data["latest_pushed"] = rpushed[:10]
                        break

                print(f"[graphql] OK: {data['public_repos']} public repos, {data['total_contributions']} contributions (12M), latest={data['latest_repo']}")
                return data
        except Exception as exc:
            print(f"[graphql] Warning: {exc} (falling back to public REST)")

    try:
        user_info = http_json(f"https://api.github.com/users/{username}")
        repos = http_json(f"https://api.github.com/users/{username}/repos?per_page=100&sort=pushed")
        data["source"] = "rest"
        data["public_repos"] = int(user_info.get("public_repos", data["public_repos"]))
        if isinstance(repos, list) and repos:
            langs, lsub = group_languages_from_repos(repos)
            if langs:
                data["langs"] = langs
                data["langs_subtitle"] = lsub
            for r in repos:
                rname = str(r.get("name") or "")
                rpushed = str(r.get("pushed_at") or "")
                if not r.get("fork") and rname and rname.lower() != username.lower():
                    data["latest_repo"] = rname
                    data["latest_pushed"] = rpushed[:10]
                    break
        print(f"[rest] OK: {data['public_repos']} public repos, latest={data['latest_repo']} (GraphQL contributions will sync via Actions)")
    except Exception as exc:
        print(f"[rest] Warning: {exc} (using verified config fallback)")

    return data


def deterministic_preview_grid(weeks_count: int = 34) -> list[list[int]]:
    grid: list[list[int]] = []
    for w in range(weeks_count):
        col: list[int] = []
        for d in range(7):
            val = (math.sin(w * 0.36 + d * 0.48) * 0.4 + 0.5) * 0.7 + (math.cos(w * 0.8 - d * 1.1) * 0.5 + 0.5) * 0.3
            lv = 4 if val > 0.84 else 3 if val > 0.66 else 2 if val > 0.46 else 1 if val > 0.25 else 0
            col.append(lv)
        grid.append(col)
    return grid


# ---------------- SVG RENDERERS (STRICT SCALE: 12 / 14 / 20 / 24 / 34 / 56) ----------------

def render_hero(cfg: dict[str, Any], t: dict[str, Any], fonts: dict[str, str], suffix: str) -> str:
    k = f"hero-{suffix}"
    h = 324
    fact_xs = [34, 224, 466, 672]
    fact_svg = "".join(
        f'<text x="{fact_xs[i]}" y="204" fill="{t["micro"]}" font-size="12" font-weight="500" letter-spacing="0.08em" font-family="{MONO}">{x(lbl)}</text>'
        f'<text x="{fact_xs[i]}" y="230" fill="{t["text"]}" font-size="14" font-weight="400" font-family="{SANS}">{x(val)}</text>'
        for i, (lbl, val) in enumerate(cfg["facts"])
    )
    hero_css = (
        f"@keyframes shimmerSweep{{0%{{transform:translateX(-180px);opacity:0;}}"
        f"18%{{opacity:{'0.6' if suffix == 'dark' else '0.9'};}}"
        f"62%{{opacity:{'0.5' if suffix == 'dark' else '0.8'};}}"
        f"82%,100%{{transform:translateX(860px);opacity:0;}}}}"
        f".shimmer-bar{{animation:shimmerSweep 9s ease-in-out infinite;}}"
        f"@media(prefers-reduced-motion:reduce){{.shimmer-bar{{animation:none;opacity:0;}}}}"
    )
    shimmer_defs = (
        f'<defs><clipPath id="topEdge-{k}"><rect x="16" y="1" width="848" height="2"/></clipPath>'
        f'<linearGradient id="shimmerGrad-{k}" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{t["specEdgeB"]}" stop-opacity="0"/>'
        f'<stop offset="50%" stop-color="{t["foilA"] if suffix == "dark" else "#ffffff"}" stop-opacity="1"/>'
        f'<stop offset="100%" stop-color="{t["specEdgeB"]}" stop-opacity="0"/>'
        f'</linearGradient></defs>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{h}" viewBox="0 0 880 {h}" role="img" aria-label="Mahdi Habibi profile hero">'
        f"{font_style_block(fonts, ['sans', 'mono', 'mono_m'], hero_css)}"
        f"{svg_defs(t, k)}{shimmer_defs}"
        f'<rect x="1" y="1" width="878" height="{h - 2}" rx="6" fill="url(#surf-{k})" stroke="{t["border"]}" stroke-width="1"/>'
        f'<line x1="16" y1="1.5" x2="864" y2="1.5" stroke="url(#spec-{k})" stroke-width="1.3"/>'
        f'<g clip-path="url(#topEdge-{k})"><rect class="shimmer-bar" x="16" y="1" width="160" height="2" fill="url(#shimmerGrad-{k})"/></g>'
        f'<text x="34" y="34" fill="{t["text"]}" font-size="12" font-weight="500" letter-spacing="0.1em" font-family="{MONO}">{x(cfg["masthead_left"])}</text>'
        f'<text x="846" y="34" text-anchor="end" fill="{t["muted"]}" font-size="12" font-weight="400" letter-spacing="0.06em" font-family="{MONO}">{x(cfg["masthead_right"])}</text>'
        f'<line x1="34" y1="48" x2="846" y2="48" stroke="{t["border"]}" stroke-width="1"/>'
        f'<text x="34" y="84" fill="{t["micro"]}" font-size="12" font-weight="500" letter-spacing="0.1em" font-family="{MONO}">{x(cfg["eyebrow"])}</text>'
        f'<text x="34" y="148" fill="{t["text"]}" font-size="56" font-weight="600" letter-spacing="-0.03em" font-family="{SANS}">'
        f'{x(cfg["first_name"])} <tspan fill="url(#foil-{k})">{x(cfg["last_name"])}</tspan></text>'
        f'<line x1="34" y1="172" x2="846" y2="172" stroke="{t["border"]}" stroke-width="1"/>'
        f'<line x1="34" y1="172" x2="128" y2="172" stroke="url(#foil-{k})" stroke-width="1.8"/>'
        f"{fact_svg}"
        f'<line x1="34" y1="268" x2="846" y2="268" stroke="{t["border"]}" stroke-width="1"/>'
        f'<text x="34" y="298" fill="{t["muted"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(cfg["location_line"])}</text>'
        f'<text x="846" y="298" text-anchor="end" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(cfg["off_duty_line"])}</text>'
        "</svg>"
    )


def render_metrics(data: dict[str, Any], t: dict[str, Any], fonts: dict[str, str], suffix: str) -> str:
    k = f"metrics-{suffix}"
    if data["has_contributions"] and data["total_contributions"] is not None:
        items = [
            (f"{data['total_contributions']:,}", "CONTRIBUTIONS (12M)"),
            (f"{data['public_repos']:02d}", "PUBLIC REPOSITORIES"),
            (f"{data['live_deployed_apps']:02d}", "LIVE DEPLOYED APPS"),
            ("BRIN", "RESEARCH INTERN"),
        ]
    else:
        items = [
            (f"{data['public_repos']:02d}", "PUBLIC REPOSITORIES"),
            (f"{data['live_deployed_apps']:02d}", "LIVE DEPLOYED APPS"),
            ("BRIN", "RESEARCH INTERN"),
            (f"{data['ctf_count']:02d}", "CTF COMPETITIONS"),
        ]
    cols = []
    for i, (num, lbl) in enumerate(items):
        cx = 110 + i * 220
        div = f'<line x1="{i * 220}" y1="20" x2="{i * 220}" y2="88" stroke="{t["border"]}" stroke-width="1"/>' if i > 0 else ""
        cols.append(
            f"{div}"
            f'<text x="{cx}" y="54" text-anchor="middle" fill="url(#foil-{k})" font-size="34" font-weight="600" letter-spacing="-0.02em" font-family="{SANS}">{x(num)}</text>'
            f'<text x="{cx}" y="80" text-anchor="middle" fill="{t["micro"]}" font-size="12" font-weight="500" letter-spacing="0.06em" font-family="{MONO}">{x(lbl)}</text>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="108" viewBox="0 0 880 108" role="img" aria-label="Key profile metrics">'
        f"{font_style_block(fonts, ['sans', 'mono_m'])}"
        f"{svg_defs(t, k)}"
        f'<line x1="0" y1="1" x2="880" y2="1" stroke="url(#spec-{k})" stroke-width="1.2"/>'
        f"{''.join(cols)}"
        f'<line x1="0" y1="107" x2="880" y2="107" stroke="{t["border"]}" stroke-width="1"/>'
        "</svg>"
    )


def render_spotlight(item: dict[str, Any], t: dict[str, Any], fonts: dict[str, str], suffix: str) -> str:
    k = f"{item['slug']}-{suffix}"
    if item["diagram"] == "pulse":
        spot_css = (
            "@keyframes pulseRing{0%,100%{opacity:0.25;transform:scale(0.85);}"
            "50%{opacity:0.95;transform:scale(1.22);}}"
            ".pulse-ring{transform-origin:148px 18px;animation:pulseRing 4.5s ease-in-out infinite;}"
            "@media(prefers-reduced-motion:reduce){.pulse-ring{animation:none;opacity:0.6;}}"
        )
        diagram = (
            f'<g transform="translate(598, 32)">'
            f'<rect x="0" y="0" width="250" height="116" rx="4" fill="{t["well"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<line x1="18" y1="54" x2="232" y2="54" stroke="{t["border"]}" stroke-dasharray="2 3" stroke-width="1"/>'
            f'<path d="M18 54 L60 54 L76 42 L90 66 L108 54 L132 54 L148 18 L164 80 L180 54 L232 54" fill="none" stroke="{t["text"]}" stroke-width="1.6" stroke-linejoin="round"/>'
            f'<circle cx="148" cy="18" r="3.5" fill="{t["foilA"]}"/>'
            f'<circle class="pulse-ring" cx="148" cy="18" r="8" fill="none" stroke="{t["muted"]}" stroke-width="1"/>'
            f'<text x="18" y="100" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(item["diagram_label"])}</text>'
            "</g>"
        )
    else:
        spot_css = (
            "@keyframes ragFlow{to{stroke-dashoffset:-20;}}"
            ".rag-flow{animation:ragFlow 6s linear infinite;}"
            "@media(prefers-reduced-motion:reduce){.rag-flow{animation:none;}}"
        )
        diagram = (
            f'<g transform="translate(598, 32)">'
            f'<rect x="0" y="0" width="250" height="116" rx="4" fill="{t["well"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<g stroke="{t["micro"]}" stroke-width="1">'
            f'<line class="rag-flow" stroke-dasharray="4 6" x1="48" y1="32" x2="125" y2="52"/>'
            f'<line class="rag-flow" stroke-dasharray="4 6" x1="48" y1="72" x2="125" y2="52"/>'
            f'<line class="rag-flow" stroke-dasharray="4 6" x1="125" y1="52" x2="202" y2="32"/>'
            f'<line class="rag-flow" stroke-dasharray="4 6" x1="125" y1="52" x2="202" y2="72"/>'
            "</g>"
            f'<circle cx="48" cy="32" r="6" fill="{t["cardTop"]}" stroke="{t["text"]}" stroke-width="1.2"/>'
            f'<circle cx="48" cy="72" r="6" fill="{t["cardTop"]}" stroke="{t["muted"]}" stroke-width="1.2"/>'
            f'<circle cx="125" cy="52" r="9" fill="{t["cardTop"]}" stroke="{t["foilA"]}" stroke-width="1.5"/>'
            f'<circle cx="202" cy="32" r="6" fill="{t["cardTop"]}" stroke="{t["text"]}" stroke-width="1.2"/>'
            f'<circle cx="202" cy="72" r="6" fill="{t["cardTop"]}" stroke="{t["muted"]}" stroke-width="1.2"/>'
            f'<text x="18" y="100" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(item["diagram_label"])}</text>'
            "</g>"
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="180" viewBox="0 0 880 180" role="img" aria-label="{x(item["name"])}">'
        f"{font_style_block(fonts, ['sans', 'mono', 'mono_m'], spot_css)}"
        f"{svg_defs(t, k)}"
        f'<rect x="1" y="1" width="878" height="178" rx="6" fill="url(#surf-{k})" stroke="{t["border"]}" stroke-width="1"/>'
        f'<line x1="14" y1="1.5" x2="866" y2="1.5" stroke="url(#spec-{k})" stroke-width="1.2"/>'
        f'<text x="28" y="34" fill="{t["micro"]}" font-size="12" font-weight="500" letter-spacing="0.06em" font-family="{MONO}">{x(item["index"])} / {x(item["cat"])} · {x(item["tag"])}</text>'
        f'<text x="28" y="72" fill="{t["text"]}" font-size="24" font-weight="600" letter-spacing="-0.015em" font-family="{SANS}">{x(item["name"])}</text>'
        f'<text x="28" y="100" fill="{t["muted"]}" font-size="14" font-weight="400" font-family="{SANS}">{x(item["desc1"])}</text>'
        f'<text x="28" y="122" fill="{t["muted"]}" font-size="14" font-weight="400" font-family="{SANS}">{x(item["desc2"])}</text>'
        f'<text x="28" y="154" fill="{t["text"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(item["stack"])}</text>'
        f'<text x="572" y="154" text-anchor="end" fill="{t["muted"]}" font-size="14" font-weight="400" font-family="{MONO}">&#x2197;</text>'
        f"{diagram}"
        "</svg>"
    )


def render_index_card(item: dict[str, Any], t: dict[str, Any], fonts: dict[str, str], suffix: str) -> str:
    k = f"{item['slug']}-{suffix}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="428" height="176" viewBox="0 0 428 176" role="img" aria-label="{x(item["name"])}">'
        f"{font_style_block(fonts, ['sans', 'mono', 'mono_m'])}"
        f"{svg_defs(t, k)}"
        f'<rect x="1" y="1" width="426" height="174" rx="5" fill="url(#surf-{k})" stroke="{t["border"]}" stroke-width="1"/>'
        f'<line x1="12" y1="1.5" x2="416" y2="1.5" stroke="url(#spec-{k})" stroke-width="1"/>'
        f'<text x="22" y="30" fill="{t["micro"]}" font-size="12" font-weight="500" font-family="{MONO}">{x(item["index"])} / {x(item["cat"])}</text>'
        f'<text x="406" y="30" text-anchor="end" fill="{t["muted"]}" font-size="12" font-weight="500" font-family="{MONO}">{x(item["tag"])}</text>'
        f'<line x1="22" y1="42" x2="406" y2="42" stroke="{t["border"]}" stroke-width="1"/>'
        f'<text x="22" y="74" fill="{t["text"]}" font-size="20" font-weight="600" letter-spacing="-0.015em" font-family="{SANS}">{x(item["name"])}</text>'
        f'<text x="22" y="101" fill="{t["muted"]}" font-size="14" font-weight="400" font-family="{SANS}">{x(item["desc1"])}</text>'
        f'<text x="22" y="122" fill="{t["muted"]}" font-size="14" font-weight="400" font-family="{SANS}">{x(item["desc2"])}</text>'
        f'<line x1="22" y1="138" x2="406" y2="138" stroke="{t["border"]}" stroke-width="1"/>'
        f'<text x="22" y="158" fill="{t["text"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(item["stack"])}</text>'
        f'<text x="406" y="158" text-anchor="end" fill="{t["muted"]}" font-size="14" font-weight="400" font-family="{MONO}">&#x2197;</text>'
        "</svg>"
    )


def render_skyline(data: dict[str, Any], t: dict[str, Any], fonts: dict[str, str], suffix: str) -> str:
    k = f"sky-{suffix}"
    if data["has_contributions"] and data["weeks"]:
        raw_weeks = data["weeks"][-34:]
        max_c = max(1, max(int(d["contributionCount"]) for w in raw_weeks for d in w["contributionDays"]))
        grid: list[list[tuple[int, int]]] = []
        for w in raw_weeks:
            col = []
            days = w["contributionDays"]
            for di in range(7):
                cnt = int(days[di]["contributionCount"]) if di < len(days) else 0
                if cnt == 0:
                    lv = 0
                else:
                    ratio = cnt / max_c
                    lv = 4 if ratio > 0.72 else 3 if ratio > 0.45 else 2 if ratio > 0.22 else 1
                col.append((lv, cnt))
            grid.append(col)
        hero_stat = f"{data['total_contributions']:,}"
        sub1 = f"{data['active_days']} active days (12M)"
        sub2 = f"Peak: {data['busiest_count']} ({data['busiest_date']})"
    else:
        raw_lv = deterministic_preview_grid(34)
        grid = [[(lv, lv * 4) for lv in col] for col in raw_lv]
        hero_stat = "LIVE"
        sub1 = "Synced via GitHub Actions"
        sub2 = "(Preview pattern)"

    weeks_n = len(grid)
    tile_w, tile_h = 14.0, 7.0
    hw, hh = tile_w * 0.46, tile_h * 0.46
    prisms = []
    max_val = max(1, max(c for col in grid for _, c in col))
    for w_idx, col in enumerate(grid):
        for d_idx, (lv, cnt) in enumerate(col):
            h = 4 if lv == 0 else min(58, max(9, 7 + round((cnt / max_val) * 48)))
            sx = 258 + w_idx * (tile_w * 0.96) + d_idx * (tile_w * 0.52)
            sy = 100 + d_idx * (tile_h * 0.9) + (weeks_n - w_idx) * 0.8
            top = f"{sx:.1f},{sy - h:.1f} {sx + hw:.1f},{sy - h + hh:.1f} {sx:.1f},{sy - h + hh * 2:.1f} {sx - hw:.1f},{sy - h + hh:.1f}"
            left = f"{sx - hw:.1f},{sy - h + hh:.1f} {sx:.1f},{sy - h + hh * 2:.1f} {sx:.1f},{sy + hh * 2:.1f} {sx - hw:.1f},{sy + hh:.1f}"
            right = f"{sx + hw:.1f},{sy - h + hh:.1f} {sx:.1f},{sy - h + hh * 2:.1f} {sx:.1f},{sy + hh * 2:.1f} {sx + hw:.1f},{sy + hh:.1f}"
            prisms.append((
                d_idx * 100 + w_idx,
                f'<g><polygon points="{left}" fill="{t["cubeLeft"][lv]}"/>'
                f'<polygon points="{right}" fill="{t["cubeRight"][lv]}"/>'
                f'<polygon points="{top}" fill="{t["cubeTop"][lv]}"/></g>',
            ))
    prisms.sort(key=lambda p: p[0])

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="226" viewBox="0 0 880 226" role="img" aria-label="3D contribution skyline">'
        f"{font_style_block(fonts, ['sans', 'mono', 'mono_m'])}"
        f"{svg_defs(t, k)}"
        f'<rect x="1" y="1" width="878" height="224" rx="6" fill="url(#surf-{k})" stroke="{t["border"]}" stroke-width="1"/>'
        f'<line x1="14" y1="1.5" x2="866" y2="1.5" stroke="url(#spec-{k})" stroke-width="1.2"/>'
        f'<text x="28" y="36" fill="{t["micro"]}" font-size="12" font-weight="500" letter-spacing="0.08em" font-family="{MONO}">SILVER SKYLINE · 3D</text>'
        f'<text x="28" y="78" fill="url(#foil-{k})" font-size="34" font-weight="600" letter-spacing="-0.02em" font-family="{SANS}">{x(hero_stat)}</text>'
        f'<text x="28" y="108" fill="{t["muted"]}" font-size="14" font-weight="400" font-family="{SANS}">{x(sub1)}</text>'
        f'<text x="28" y="132" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(sub2)}</text>'
        f'<text x="28" y="198" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">GitHub GraphQL · Daily</text>'
        f'<g transform="translate(22, 16)">{"".join(p[1] for p in prisms)}</g>'
        "</svg>"
    )


def render_stats(data: dict[str, Any], t: dict[str, Any], fonts: dict[str, str], suffix: str) -> str:
    k = f"stats-{suffix}"
    if data["has_contributions"]:
        commits_val = f"{data['commits_12m']:,}"
        prs_val = f"{data['prs_and_reviews']:,}"
        streak_val = f"{data['current_streak']}d / {data['best_streak']}d"
        live_flag = False
    else:
        commits_val = "SYNCING"
        prs_val = "SYNCING"
        streak_val = "SYNCING"
        live_flag = True

    stats = [
        ("Public Repositories", f"{data['public_repos']}", False),
        ("Live Deployed Apps", f"{data['live_deployed_apps']}", False),
        ("Commits (Last 12M)", commits_val, live_flag),
        ("PRs & Reviews (12M)", prs_val, live_flag),
        ("Current / Best Streak", streak_val, live_flag),
    ]
    rows_svg = []
    for i, (lbl, val, is_pending) in enumerate(stats):
        y = 82 + i * 32
        div = f'<line x1="28" y1="{y + 11}" x2="404" y2="{y + 11}" stroke="{t["border"]}" stroke-opacity="0.7" stroke-width="1"/>' if i < len(stats) - 1 else ""
        rows_svg.append(
            f'<text x="28" y="{y}" fill="{t["muted"]}" font-size="14" font-weight="400" font-family="{SANS}">{x(lbl)}</text>'
            f'<text x="404" y="{y}" text-anchor="end" fill="{t["micro"] if is_pending else t["text"]}" font-size="14" font-weight="500" font-family="{MONO}">{x(val)}</text>'
            f"{div}"
        )

    langs = data["langs"][:4]
    bx = 460.0
    total_w = 392.0
    bar_svg = []
    legend_svg = []
    for i, l in enumerate(langs):
        seg_w = (460.0 + total_w - bx) if i == len(langs) - 1 else total_w * (float(l["pct"]) / 100.0)
        bar_svg.append(f'<rect x="{bx:.1f}" y="70" width="{max(4.0, seg_w - 2.5):.1f}" height="12" fill="{t["langs"][i]}"/>')
        bx += seg_w
        ly = 114 + i * 28
        legend_svg.append(
            f'<rect x="460" y="{ly - 9}" width="10" height="10" fill="{t["langs"][i]}" stroke="{t["border"]}" stroke-width="0.6"/>'
            f'<text x="480" y="{ly}" fill="{t["text"]}" font-size="14" font-weight="400" font-family="{SANS}">{x(l["name"])}</text>'
            f'<text x="852" y="{ly}" text-anchor="end" fill="{t["muted"]}" font-size="12" font-weight="500" font-family="{MONO}">{x(l["note"])}</text>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="252" viewBox="0 0 880 252" role="img" aria-label="GitHub stats and language mix">'
        f"{font_style_block(fonts, ['sans', 'mono', 'mono_m'])}"
        f"{svg_defs(t, k)}"
        f'<rect x="1" y="1" width="878" height="250" rx="6" fill="url(#surf-{k})" stroke="{t["border"]}" stroke-width="1"/>'
        f'<line x1="14" y1="1.5" x2="866" y2="1.5" stroke="url(#spec-{k})" stroke-width="1"/>'
        f'<line x1="432" y1="24" x2="432" y2="228" stroke="{t["border"]}" stroke-width="1"/>'
        f'<text x="28" y="36" fill="{t["text"]}" font-size="12" font-weight="500" letter-spacing="0.08em" font-family="{MONO}">GITHUB STATS</text>'
        f'<text x="404" y="36" text-anchor="end" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">GRAPHQL</text>'
        f'<line x1="28" y1="48" x2="404" y2="48" stroke="{t["border"]}" stroke-width="1"/>'
        f"{''.join(rows_svg)}"
        f'<text x="460" y="36" fill="{t["text"]}" font-size="12" font-weight="500" letter-spacing="0.08em" font-family="{MONO}">LANGUAGE MIX</text>'
        f'<text x="852" y="36" text-anchor="end" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(data["langs_subtitle"])}</text>'
        f'<line x1="460" y1="48" x2="852" y2="48" stroke="{t["border"]}" stroke-width="1"/>'
        f"{''.join(bar_svg)}"
        f"{''.join(legend_svg)}"
        f'<text x="460" y="228" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(data["langs_footnote"])}</text>'
        "</svg>"
    )


def render_activity(data: dict[str, Any], t: dict[str, Any], fonts: dict[str, str], suffix: str) -> str:
    k = f"act-{suffix}"
    x0, y0, w, h = 28.0, 58.0, 824.0, 62.0

    if data["has_contributions"] and data["days"]:
        recent = data["days"][-90:]
        vals = [int(d["contributionCount"]) for d in recent]
        max_v = max(1, max(vals))
        peak_i = vals.index(max(vals))
        peak_label = f"peak: {vals[peak_i]}"
        right_label = f"{sum(vals):,} in 90d"
        raw_weeks = data["weeks"][-52:]
        all_max = max(1, max(int(d["contributionCount"]) for wk in raw_weeks for d in wk["contributionDays"]))
        cells = []
        for col_i, wk in enumerate(raw_weeks):
            days = wk["contributionDays"]
            for row_i in range(4):
                c_slice = days[row_i * 2 : row_i * 2 + 2]
                cnt = sum(int(d["contributionCount"]) for d in c_slice)
                if cnt == 0:
                    lv = 0
                else:
                    ratio = cnt / (all_max * 1.6)
                    lv = 4 if ratio > 0.72 else 3 if ratio > 0.45 else 2 if ratio > 0.2 else 1
                cells.append(f'<rect x="{28 + col_i * 15.9:.1f}" y="{144 + row_i * 10}" width="12.5" height="7.5" fill="{t["heat"][lv]}"/>')
        foot_left = "Daily sync via GitHub GraphQL"
    else:
        n = 36
        vals = [int(22 + 34 * (math.sin(i * 0.42) * 0.5 + 0.5) + 26 * (math.cos(i * 1.13) * 0.5 + 0.5)) for i in range(n)]
        vals[28] = 92
        max_v = 100
        peak_i = 28
        peak_label = "peak"
        right_label = "PREVIEW"
        preview = deterministic_preview_grid(52)
        cells = []
        for col_i in range(52):
            for row_i in range(4):
                lv = preview[col_i][row_i]
                cells.append(f'<rect x="{28 + col_i * 15.9:.1f}" y="{144 + row_i * 10}" width="12.5" height="7.5" fill="{t["heat"][lv]}"/>')
        foot_left = "Synced via GitHub Actions"

    n_pts = len(vals)
    coords = [(x0 + (i / max(1, n_pts - 1)) * w, y0 + h - (v / max_v) * h) for i, v in enumerate(vals)]
    line_d = " ".join(f"{'M' if i == 0 else 'L'} {px:.1f} {py:.1f}" for i, (px, py) in enumerate(coords))
    peak_x, peak_y = coords[peak_i]
    lbl_anchor = "end" if peak_x > 160 else "start"
    lbl_x = peak_x - 14 if peak_x > 160 else peak_x + 14

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="224" viewBox="0 0 880 224" role="img" aria-label="90-day activity sparkline and heatmap">'
        f"{font_style_block(fonts, ['mono', 'mono_m'])}"
        f"{svg_defs(t, k)}"
        f'<rect x="1" y="1" width="878" height="222" rx="6" fill="url(#surf-{k})" stroke="{t["border"]}" stroke-width="1"/>'
        f'<line x1="14" y1="1.5" x2="866" y2="1.5" stroke="url(#spec-{k})" stroke-width="1"/>'
        f'<text x="28" y="32" fill="{t["text"]}" font-size="12" font-weight="500" letter-spacing="0.08em" font-family="{MONO}">90-DAY ACTIVITY &amp; HEATMAP</text>'
        f'<text x="852" y="32" text-anchor="end" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(right_label)}</text>'
        f'<line x1="28" y1="{y0:.0f}" x2="852" y2="{y0:.0f}" stroke="{t["border"]}" stroke-dasharray="2 4" stroke-width="1"/>'
        f'<line x1="28" y1="{y0 + h:.0f}" x2="852" y2="{y0 + h:.0f}" stroke="{t["border"]}" stroke-width="1"/>'
        f'<path d="{line_d}" fill="none" stroke="{t["text"]}" stroke-width="1.6" stroke-linejoin="round"/>'
        f'<circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="3.6" fill="{t["foilA"]}"/>'
        f'<circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="7.5" fill="none" stroke="{t["micro"]}" stroke-width="0.9"/>'
        f'<text x="{lbl_x:.1f}" y="{peak_y + 4:.1f}" text-anchor="{lbl_anchor}" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(peak_label)}</text>'
        f"{''.join(cells)}"
        f'<text x="28" y="206" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(foot_left)}</text>'
        f'<text x="852" y="206" text-anchor="end" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">Less · More</text>'
        "</svg>"
    )


def render_footer(cfg: dict[str, Any], data: dict[str, Any], t: dict[str, Any], fonts: dict[str, str], suffix: str) -> str:
    k = f"foot-{suffix}"
    if data.get("latest_repo") and data.get("latest_pushed"):
        right_text = f"latest: {data['latest_repo']} ({data['latest_pushed']}) · synced {data['updated_utc']}"
    else:
        right_text = f"synced {data['updated_utc']}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="48" viewBox="0 0 880 48" role="img" aria-label="Profile colophon">'
        f"{font_style_block(fonts, ['sans', 'mono'])}"
        f"{svg_defs(t, k)}"
        f'<text x="0" y="28" fill="{t["text"]}" font-size="14" font-weight="600" font-family="{SANS}">'
        f'{x(cfg["first_name"])} <tspan fill="url(#foil-{k})">{x(cfg["last_name"])}</tspan></text>'
        f'<text x="108" y="28" fill="{t["muted"]}" font-size="14" font-weight="400" font-family="{SANS}">· Research Intern, BRIN</text>'
        f'<text x="880" y="28" text-anchor="end" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(right_text)}</text>'
        "</svg>"
    )


def render_linkedin_banner(cfg: dict[str, Any], t: dict[str, Any], fonts: dict[str, str]) -> str:
    """Render 1584x396 LinkedIn cover banner matching the Brushed Silver Monochrome GitHub profile.

    Leaves bottom-left (x=0..460, y=160..396) uncluttered for LinkedIn's circular avatar safe zone.
    """
    k = "linkedin-dark"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1584" height="396" viewBox="0 0 1584 396" role="img" aria-label="LinkedIn cover banner for Mahdi Habibi">'
        f"{font_style_block(fonts, ['sans', 'mono', 'mono_m'])}"
        f"{svg_defs(t, k)}"
        # Base matte obsidian surface with gentle anodized depth
        f'<rect x="0" y="0" width="1584" height="396" fill="url(#surf-{k})"/>'
        f'<line x1="0" y1="1.5" x2="1584" y2="1.5" stroke="url(#spec-{k})" stroke-width="2"/>'
        # Subtle architectural registration lines (right canvas only, respecting avatar safe zone)
        f'<line x1="480" y1="48" x2="480" y2="348" stroke="{t["border"]}" stroke-width="1" stroke-opacity="0.8"/>'
        f'<line x1="480" y1="90" x2="1508" y2="90" stroke="{t["border"]}" stroke-width="1" stroke-opacity="0.55"/>'
        f'<line x1="480" y1="306" x2="1508" y2="306" stroke="{t["border"]}" stroke-width="1" stroke-opacity="0.55"/>'
        # Quiet corner hairline marks
        f'<g stroke="{t["micro"]}" stroke-width="1" opacity="0.45">'
        f'<path d="M1496 36 H1512 V52"/>'
        f'<path d="M1496 360 H1512 V344"/>'
        f'</g>'
        # Top-right coordinate meta
        f'<text x="528" y="64" fill="{t["micro"]}" font-size="14" font-weight="500" letter-spacing="0.12em" font-family="{MONO}">{x(cfg["eyebrow"])}</text>'
        f'<text x="1488" y="64" text-anchor="end" fill="{t["muted"]}" font-size="14" font-weight="400" letter-spacing="0.08em" font-family="{MONO}">{x(cfg["masthead_right"])}</text>'
        # Display Name
        f'<text x="528" y="198" fill="{t["text"]}" font-size="78" font-weight="600" letter-spacing="-0.03em" font-family="{SANS}">'
        f'{x(cfg["first_name"])} <tspan fill="url(#foil-{k})">{x(cfg["last_name"])}</tspan></text>'
        # Silver rule accent under name
        f'<line x1="528" y1="226" x2="1488" y2="226" stroke="{t["border"]}" stroke-width="1"/>'
        f'<line x1="528" y1="226" x2="660" y2="226" stroke="url(#foil-{k})" stroke-width="2.2"/>'
        # Executive role line
        f'<text x="528" y="272" fill="{t["muted"]}" font-size="20" font-weight="400" font-family="{SANS}">Research Intern, BRIN  ·  Computer Vision, Hybrid RAG &amp; Cryptography</text>'
        # Bottom-right links
        f'<text x="528" y="346" fill="{t["text"]}" font-size="15" font-weight="500" letter-spacing="0.03em" font-family="{MONO}">github.com/MahdiHbb1</text>'
        f'<text x="760" y="346" fill="{t["micro"]}" font-size="15" font-weight="400" font-family="{MONO}">·</text>'
        f'<text x="790" y="346" fill="{t["muted"]}" font-size="15" font-weight="400" letter-spacing="0.03em" font-family="{MONO}">mahdihabibi.vercel.app</text>'
        f'<text x="1488" y="346" text-anchor="end" fill="{t["micro"]}" font-size="14" font-weight="400" font-family="{MONO}">MH</text>'
        "</svg>"
    )


def fetch_research_notes(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    notes_repo = str(cfg.get("notes_repo") or "").strip()
    fallback = list(cfg.get("fallback_notes") or [])[:3]
    if not notes_repo:
        return fallback

    token = os.environ.get("GH_STATS_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"bearer {token}"

    url = f"https://api.github.com/repos/{notes_repo}/contents/notes/index.json"
    try:
        resp = http_json(url, headers=headers)
        raw_b64 = resp.get("content", "")
        if not raw_b64:
            return fallback
        parsed = json.loads(base64.b64decode(raw_b64).decode("utf-8"))
        if isinstance(parsed, list) and parsed:
            cleaned = [item for item in parsed if isinstance(item, dict) and item.get("title") and item.get("path")]
            if cleaned:
                cleaned.sort(key=lambda item: str(item.get("date") or ""), reverse=True)
                print(f"[notes] Synced {min(3, len(cleaned))} note(s) from {notes_repo}")
                return cleaned[:3]
    except Exception as exc:
        print(f"[notes] Warning: {exc} (using fallback_notes from config)")
    return fallback


def truncate_text(value: str, limit: int) -> str:
    clean = " ".join(str(value).split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 3].rstrip() + "..."


def render_notes(notes: list[dict[str, Any]], t: dict[str, Any], fonts: dict[str, str], suffix: str) -> str:
    k = f"notes-{suffix}"
    items = notes[:3]
    h = 264
    rows_svg = []
    for i, note in enumerate(items):
        y_base = 74 + i * 62
        cat = str(note.get("category") or "NOTE").upper()
        date_str = str(note.get("date") or "")
        title = truncate_text(str(note.get("title") or ""), 84)
        summary = truncate_text(str(note.get("summary") or ""), 112)
        src_full = str(note.get("source_repo") or "")
        src_short = src_full.split("/")[-1] if src_full else "research-notes"
        div = (
            f'<line x1="28" y1="{y_base + 50}" x2="852" y2="{y_base + 50}" stroke="{t["border"]}" stroke-opacity="0.8" stroke-width="1"/>'
            if i < len(items) - 1
            else ""
        )
        rows_svg.append(
            f'<text x="28" y="{y_base}" fill="{t["micro"]}" font-size="12" font-weight="500" letter-spacing="0.06em" font-family="{MONO}">{i + 1:02d} / {x(cat)}</text>'
            f'<text x="852" y="{y_base}" text-anchor="end" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(date_str)}</text>'
            f'<text x="28" y="{y_base + 21}" fill="{t["text"]}" font-size="14" font-weight="600" font-family="{SANS}">{x(title)}</text>'
            f'<text x="852" y="{y_base + 21}" text-anchor="end" fill="{t["muted"]}" font-size="12" font-weight="400" font-family="{MONO}">{x(src_short)} &#x2197;</text>'
            f'<text x="28" y="{y_base + 39}" fill="{t["muted"]}" font-size="12" font-weight="400" font-family="{SANS}">{x(summary)}</text>'
            f"{div}"
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{h}" viewBox="0 0 880 {h}" role="img" aria-label="Research and engineering notes">'
        f"{font_style_block(fonts, ['sans', 'mono', 'mono_m'])}"
        f"{svg_defs(t, k)}"
        f'<rect x="1" y="1" width="878" height="{h - 2}" rx="6" fill="url(#surf-{k})" stroke="{t["border"]}" stroke-width="1"/>'
        f'<line x1="14" y1="1.5" x2="866" y2="1.5" stroke="url(#spec-{k})" stroke-width="1.2"/>'
        f'<text x="28" y="34" fill="{t["text"]}" font-size="12" font-weight="500" letter-spacing="0.08em" font-family="{MONO}">RESEARCH &amp; ENGINEERING NOTES</text>'
        f'<text x="852" y="34" text-anchor="end" fill="{t["micro"]}" font-size="12" font-weight="400" font-family="{MONO}">SYNCED · RESEARCH-NOTES</text>'
        f'<line x1="28" y1="48" x2="852" y2="48" stroke="{t["border"]}" stroke-width="1"/>'
        f"{''.join(rows_svg)}"
        "</svg>"
    )


def sync_readme_notes(notes: list[dict[str, Any]], cfg: dict[str, Any]) -> None:
    readme_path = ROOT / "README.md"
    notes_repo = str(cfg.get("notes_repo") or "").strip()
    if not readme_path.exists() or not notes_repo:
        return
    start_marker = "<!-- NOTES:START -->"
    end_marker = "<!-- NOTES:END -->"
    original = readme_path.read_text(encoding="utf-8")
    if start_marker not in original or end_marker not in original:
        return

    lines = [
        "| Date | Topic | Note | Source |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for note in notes[:3]:
        date_str = str(note.get("date") or "")
        cat = str(note.get("category") or "NOTE").upper()
        title = str(note.get("title") or "").replace("|", "/")
        path = str(note.get("path") or "").lstrip("/")
        note_url = f"https://github.com/{notes_repo}/blob/main/{path}"
        src_full = str(note.get("source_repo") or "")
        src_short = src_full.split("/")[-1] if src_full else "research-notes"
        src_url = f"https://github.com/{src_full}" if src_full else f"https://github.com/{notes_repo}"
        lines.append(f"| `{date_str}` | `{cat}` | [{title}]({note_url}) | [{src_short}]({src_url}) |")

    before, rest = original.split(start_marker, 1)
    _, after = rest.split(end_marker, 1)
    updated = f"{before}{start_marker}\n" + "\n".join(lines) + f"\n{end_marker}{after}"
    if updated != original:
        readme_path.write_text(updated, encoding="utf-8", newline="\n")
        print("[notes] Updated README.md notes table")


def write_svg(name: str, content: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / name).write_text(content, encoding="utf-8", newline="\n")


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    fonts = load_font_b64()
    print(f"[fonts] Loaded {len(fonts)}/{len(FONT_SPECS)} embedded Latin WOFF2 fonts")

    data = fetch_profile_data(cfg)
    notes = fetch_research_notes(cfg)
    sync_readme_notes(notes, cfg)

    count = 0
    for suffix, t in THEMES.items():
        write_svg(f"hero-{suffix}.svg", render_hero(cfg, t, fonts, suffix))
        count += 1
        write_svg(f"metrics-{suffix}.svg", render_metrics(data, t, fonts, suffix))
        count += 1
        for sp in cfg["spotlights"]:
            write_svg(f"{sp['slug']}-{suffix}.svg", render_spotlight(sp, t, fonts, suffix))
            count += 1
        for card in cfg["index_cards"]:
            write_svg(f"{card['slug']}-{suffix}.svg", render_index_card(card, t, fonts, suffix))
            count += 1
        write_svg(f"notes-{suffix}.svg", render_notes(notes, t, fonts, suffix))
        count += 1
        write_svg(f"skyline-{suffix}.svg", render_skyline(data, t, fonts, suffix))
        count += 1
        write_svg(f"stats-{suffix}.svg", render_stats(data, t, fonts, suffix))
        count += 1
        write_svg(f"activity-{suffix}.svg", render_activity(data, t, fonts, suffix))
        count += 1
        write_svg(f"footer-{suffix}.svg", render_footer(cfg, data, t, fonts, suffix))
        count += 1

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    (EXPORT_DIR / "linkedin-banner.svg").write_text(
        render_linkedin_banner(cfg, THEMES["dark"], fonts), encoding="utf-8", newline="\n"
    )
    print(f"[done] Generated {count} SVGs in {OUT_DIR} + LinkedIn banner in {EXPORT_DIR} (source={data['source']})")


if __name__ == "__main__":
    main()
