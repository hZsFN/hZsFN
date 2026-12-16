#!/usr/bin/env python3
"""
Dual-theme "THE FOUNDATION // TIMELESS ARCHIVE x STARLIGHT CLOCKWORK"
SVG Generator for @hZsFN (hZs-1).

Visual DNA synthesized from refs 1, 2, 6, 7:
  - Light Mode (Daylight Architectural Monograph):
      Crisp blueprint paper (#F5F7FA / #FFFFFF), stark black label bars (#0B0F19)
      with neon-yellow square markers (#FACC15), Klein/Blueprint cobalt blue (#1D4ED8),
      singularity violet (#7C3AED), hollow outline index typography, barcodes & scales.
  - Dark Mode (Abyssal Rift x Starlight Clockwork):
      Deep starlight cosmos (#070B14 / #0B1120), holographic astrolabe blue (#38BDF8 / #3B82F6),
      gilded clockwork gold (#F5C451 / #FACC15), rift singularity violet (#A855F7),
      crisp geometric reticles & starlight dots.

Generates:
  - assets/identity-bar-{dark,light}.svg
  - assets/card-{repo}-{dark,light}.svg  (6 pinned featured missions)
  - assets/telemetry-{dark,light}.svg
  - assets/footer-{dark,light}.svg
"""

from __future__ import annotations

import html
import json
import os
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

USERNAME = "hZsFN"
DISPLAY_NAME = "hZs-1"
ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

FONT_SANS = (
    "'Segoe UI', -apple-system, BlinkMacSystemFont, 'PingFang SC', "
    "'Hiragino Sans GB', 'Microsoft YaHei', sans-serif"
)
FONT_MONO = (
    "'Cascadia Code', 'JetBrains Mono', 'SFMono-Regular', "
    "Consolas, 'Liberation Mono', monospace"
)

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#070B14",
        "bg_card": "#0B1120",
        "bg_panel": "#090E1B",
        "bg_pill": "#111B30",
        "border": "#1E2D4A",
        "border_hi": "#334E7A",
        "grid": "#101B30",
        "cross": "#3B5B8C",
        "bar_bg": "#1D4ED8",
        "bar_bg_dark": "#0F172A",
        "bar_fg": "#F8FAFC",
        "text": "#F1F5F9",
        "text_sub": "#94A3B8",
        "text_muted": "#607594",
        "outline_text": "#1D3254",
        "cobalt": "#3B82F6",
        "cobalt_dim": "#10254A",
        "cyan": "#38BDF8",
        "cyan_dim": "#0D2A42",
        "violet": "#A855F7",
        "violet_dim": "#2B1545",
        "gold": "#F5C451",
        "gold_dim": "#33260B",
        "yellow": "#FACC15",
        "green": "#34D399",
        "green_dim": "#0B2E26",
        "rust": "#FB923C",
        "track": "#162238",
    },
    "light": {
        "bg": "#F5F7FA",
        "bg_card": "#FFFFFF",
        "bg_panel": "#F0F4F9",
        "bg_pill": "#EEF3FA",
        "border": "#CBD5E1",
        "border_hi": "#0F172A",
        "grid": "#E4EBF4",
        "cross": "#64748B",
        "bar_bg": "#0B0F19",
        "bar_bg_dark": "#0B0F19",
        "bar_fg": "#FFFFFF",
        "text": "#0B0F19",
        "text_sub": "#475569",
        "text_muted": "#7C8EA6",
        "outline_text": "#D8E2F0",
        "cobalt": "#1D4ED8",
        "cobalt_dim": "#DBEAFE",
        "cyan": "#0284C7",
        "cyan_dim": "#E0F2FE",
        "violet": "#7C3AED",
        "violet_dim": "#EDE9FE",
        "gold": "#B45309",
        "gold_dim": "#FEF3C7",
        "yellow": "#FACC15",
        "green": "#059669",
        "green_dim": "#D1FAE5",
        "rust": "#EA580C",
        "track": "#E2E8F0",
    },
}

LANG_COLORS: dict[str, dict[str, str]] = {
    "HTML": {"dark": "#A855F7", "light": "#7C3AED"},
    "Python": {"dark": "#38BDF8", "light": "#1D4ED8"},
    "JavaScript": {"dark": "#F5C451", "light": "#D97706"},
    "TypeScript": {"dark": "#60A5FA", "light": "#2563EB"},
    "Rust": {"dark": "#FB923C", "light": "#EA580C"},
    "Dart": {"dark": "#2DD4BF", "light": "#0D9488"},
    "Kotlin": {"dark": "#C084FC", "light": "#9333EA"},
    "C": {"dark": "#94A3B8", "light": "#64748B"},
    "Other": {"dark": "#64748B", "light": "#94A3B8"},
}

PINNED_MISSIONS: list[dict[str, Any]] = [
    {
        "repo": "jlu-drcom-ng",
        "num": "01",
        "code": "PILLAR 01 // HUD",
        "badge": "FLAGSHIP",
        "accent": "cobalt",
        "icon": "hud",
        "title": "jlu-drcom-ng",
        "line1": "吉大校园网 Dr.COM 认证客户端 · Python + Flet HUD 面板",
        "line2": "278KB 原生核心、端口冲突自愈、错误码说人话、离线打包",
        "lang": "Python",
        "tags": ["Flet HUD", "Dr.COM", "Win32"],
    },
    {
        "repo": "dsh-default-model-lock",
        "num": "02",
        "code": "PILLAR 02 // DSH",
        "badge": "MODEL LOCK",
        "accent": "gold",
        "icon": "lock",
        "title": "dsh-default-model-lock",
        "line1": "DeepSeek Harness 全局默认模型锁定插件",
        "line2": "会话内自由切换模型不再污染全局默认，完整保留推理档位",
        "lang": "JavaScript",
        "tags": ["Cordis", "DSH", "Pin"],
    },
    {
        "repo": "aero-cull",
        "num": "03",
        "code": "PILLAR 03 // CV",
        "badge": "AVIATION",
        "accent": "cyan",
        "icon": "jet",
        "title": "aero-cull",
        "line1": "索尼 .ARW 航空摄影高速本地 AI 选片工作台",
        "line2": "YOLO11-seg 轮廓测锐 + CLIP 机翼水汽涡识别 + .xmp 联动",
        "lang": "Python",
        "tags": ["YOLO11", "CLIP", "Sony .ARW"],
    },
    {
        "repo": "dsh-swarm",
        "num": "04",
        "code": "PILLAR 04 // AGENT",
        "badge": "SWARM",
        "accent": "violet",
        "icon": "swarm",
        "title": "dsh-swarm",
        "line1": "DeepSeek Harness 多智能体蜂群协作编排插件",
        "line2": "共享留言板、git worktree 隔离、停滞看门狗与中文总览 UI",
        "lang": "JavaScript",
        "tags": ["Multi-Agent", "Worktree", "UI"],
    },
    {
        "repo": "lava-city",
        "num": "05",
        "code": "PILLAR 05 // 3D",
        "badge": "BOSS RUSH",
        "accent": "violet",
        "icon": "spire",
        "title": "lava-city",
        "line1": "熔心孤塔 · Molten Heart Spire（第一人称塔防 × Boss 战）",
        "line2": "纯 Three.js 驱动 · TRAE on Campus @ 吉林大学 第21号世界",
        "lang": "HTML",
        "tags": ["Three.js", "WebGL", "Hackathon"],
    },
    {
        "repo": "we-exec-guard",
        "num": "06",
        "code": "PILLAR 06 // RUST",
        "badge": "GUARD",
        "accent": "cobalt",
        "icon": "shield",
        "title": "we-exec-guard",
        "line1": "Wallpaper Engine 可执行文件探测与实时拦截防护工具",
        "line2": "Rust + Win32 原生 UI · NTFS ACL + ETW 无驱动双层阻断",
        "lang": "Rust",
        "tags": ["Rust 2024", "ETW", "NTFS ACL"],
    },
]

FALLBACK_STATS: dict[str, Any] = {
    "public_original_repos": 15,
    "total_stars": 25,
    "total_forks": 1,
    "repo_stars": {
        "jlu-drcom-ng": 17,
        "dsh-default-model-lock": 2,
        "aero-cull": 0,
        "dsh-swarm": 0,
        "lava-city": 0,
        "we-exec-guard": 0,
    },
    "languages": [
        ("HTML", 1692291),
        ("Python", 1643607),
        ("JavaScript", 1579140),
        ("TypeScript", 987299),
        ("Rust", 663380),
        ("Other", 740000),
    ],
}


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def fetch_json_http(url: str, token: str | None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "hZsFN-profile-generator",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_live_stats() -> dict[str, Any]:
    if os.environ.get("PROFILE_OFFLINE") == "1":
        return FALLBACK_STATS

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    repos: list[dict[str, Any]] | None = None
    try:
        repos = fetch_json_http(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner",
            token,
        )
    except Exception:
        try:
            raw = subprocess.check_output(
                ["gh", "api", f"users/{USERNAME}/repos?per_page=100&type=owner"],
                text=True,
                encoding="utf-8",
            )
            repos = json.loads(raw)
        except Exception:
            return FALLBACK_STATS

    if not isinstance(repos, list):
        return FALLBACK_STATS

    pub_orig = [r for r in repos if not r.get("private") and not r.get("fork")]
    if not pub_orig:
        return FALLBACK_STATS

    total_stars = sum(int(r.get("stargazers_count", 0)) for r in pub_orig)
    total_forks = sum(int(r.get("forks_count", 0)) for r in pub_orig)
    repo_stars = {r["name"]: int(r.get("stargazers_count", 0)) for r in pub_orig}

    lang_totals: dict[str, int] = {}
    for r in pub_orig:
        if r.get("name", "").lower() == USERNAME.lower():
            continue
        langs_url = r.get("languages_url")
        if not langs_url:
            continue
        try:
            langs = fetch_json_http(langs_url, token)
        except Exception:
            try:
                raw = subprocess.check_output(
                    ["gh", "api", f"repos/{USERNAME}/{r['name']}/languages"],
                    text=True,
                    encoding="utf-8",
                )
                langs = json.loads(raw)
            except Exception:
                continue
        if isinstance(langs, dict):
            for k, v in langs.items():
                lang_totals[k] = lang_totals.get(k, 0) + int(v)

    if lang_totals:
        sorted_langs = sorted(lang_totals.items(), key=lambda kv: -kv[1])
        top5 = sorted_langs[:5]
        other_sum = sum(v for _, v in sorted_langs[5:])
        languages = top5 + ([("Other", other_sum)] if other_sum > 0 else [])
    else:
        languages = FALLBACK_STATS["languages"]

    return {
        "public_original_repos": len(pub_orig),
        "total_stars": total_stars,
        "total_forks": total_forks,
        "repo_stars": repo_stars,
        "languages": languages,
    }


def barcode_svg(x: int, y: int, h: int, color: str, accent: str) -> str:
    """Architectural monograph barcode strip inspired by refs 2 & 6."""
    widths = [2, 1, 3, 1, 1, 2, 1, 4, 1, 2, 1, 1, 3, 2, 1, 2, 1, 3]
    out = []
    cx = x
    for i, bw in enumerate(widths):
        col = accent if i in (7, 12) else color
        out.append(f'<rect x="{cx}" y="{y}" width="{bw}" height="{h}" fill="{col}" opacity="0.85"/>')
        cx += bw + (2 if i % 3 == 0 else 1.5)
    return "".join(out)


def corner_brackets(w: int, h: int, color: str, pad: int = 8, arm: int = 8) -> str:
    return (
        f'<path d="M{pad},{pad + arm} V{pad} H{pad + arm} '
        f'M{w - pad - arm},{pad} H{w - pad} V{pad + arm} '
        f'M{pad},{h - pad - arm} V{h - pad} H{pad + arm} '
        f'M{w - pad - arm},{h - pad} H{w - pad} V{h - pad - arm}" '
        f'fill="none" stroke="{color}" stroke-width="1.2"/>'
    )


def mission_icon(icon_type: str, accent: str, accent_dim: str, muted: str) -> str:
    if icon_type == "hud":
        return f"""
    <g transform="translate(414, 24)">
      <circle cx="18" cy="18" r="16" fill="{accent_dim}" stroke="{accent}" stroke-width="1" stroke-dasharray="3 3"/>
      <polygon points="18,6 30,18 18,30 6,18" fill="none" stroke="{accent}" stroke-width="1.4"/>
      <line x1="2" y1="18" x2="10" y2="18" stroke="{accent}" stroke-width="1"/>
      <line x1="26" y1="18" x2="34" y2="18" stroke="{accent}" stroke-width="1"/>
      <circle cx="18" cy="18" r="2.6" fill="{accent}"/>
    </g>"""
    if icon_type == "lock":
        return f"""
    <g transform="translate(414, 24)">
      <rect x="2" y="2" width="32" height="32" rx="3" fill="{accent_dim}" stroke="{accent}" stroke-width="1"/>
      <path d="M13,16 V13 A5,5 0 0,1 23,13 V16" fill="none" stroke="{accent}" stroke-width="1.6" stroke-linecap="round"/>
      <rect x="11" y="16" width="14" height="11" rx="1.8" fill="none" stroke="{accent}" stroke-width="1.5"/>
      <circle cx="18" cy="21" r="1.7" fill="{accent}"/>
    </g>"""
    if icon_type == "jet":
        return f"""
    <g transform="translate(414, 24)">
      <rect x="2" y="2" width="32" height="32" rx="3" fill="{accent_dim}" stroke="{accent}" stroke-width="1"/>
      <path d="M7,11 V7 H11 M25,7 H29 V11 M7,25 V29 H11 M25,29 H29 V25" fill="none" stroke="{muted}" stroke-width="1"/>
      <path d="M18,7 L20.2,15 L29,21 L29,23 L20.2,20.5 L19.6,25.5 L23,27.5 L23,29 L18,27.6 L13,29 L13,27.5 L16.4,25.5 L15.8,20.5 L7,23 L7,21 L15.8,15 Z" fill="{accent}"/>
    </g>"""
    if icon_type == "swarm":
        return f"""
    <g transform="translate(414, 24)">
      <rect x="2" y="2" width="32" height="32" rx="3" fill="{accent_dim}" stroke="{accent}" stroke-width="1"/>
      <line x1="18" y1="10" x2="11" y2="23" stroke="{accent}" stroke-width="1.2" opacity="0.75"/>
      <line x1="18" y1="10" x2="25" y2="23" stroke="{accent}" stroke-width="1.2" opacity="0.75"/>
      <line x1="11" y1="23" x2="25" y2="23" stroke="{accent}" stroke-width="1.2" opacity="0.75"/>
      <circle cx="18" cy="10" r="3.2" fill="{accent}"/>
      <circle cx="11" cy="23" r="2.8" fill="none" stroke="{accent}" stroke-width="1.5"/>
      <circle cx="25" cy="23" r="2.8" fill="none" stroke="{accent}" stroke-width="1.5"/>
      <circle cx="18" cy="19" r="2.2" fill="{accent}"/>
    </g>"""
    if icon_type == "spire":
        return f"""
    <g transform="translate(414, 24)">
      <rect x="2" y="2" width="32" height="32" rx="3" fill="{accent_dim}" stroke="{accent}" stroke-width="1"/>
      <polygon points="18,7 22,15 20.5,27 15.5,27 14,15" fill="none" stroke="{accent}" stroke-width="1.5" stroke-linejoin="round"/>
      <circle cx="18" cy="14" r="2" fill="{accent}"/>
      <path d="M8,28 Q13,24.5 18,28 Q23,31.5 28,28" fill="none" stroke="{accent}" stroke-width="1.3" stroke-linecap="round"/>
    </g>"""
    return f"""
    <g transform="translate(414, 24)">
      <rect x="2" y="2" width="32" height="32" rx="3" fill="{accent_dim}" stroke="{accent}" stroke-width="1"/>
      <path d="M18,7 L27,11 V18.5 C27,23.8 23.1,27.6 18,29.5 C12.9,27.6 9,23.8 9,18.5 V11 Z" fill="none" stroke="{accent}" stroke-width="1.5" stroke-linejoin="round"/>
      <path d="M14.2,18.5 L16.8,21.2 L22.2,15.4" fill="none" stroke="{accent}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
    </g>"""


def render_identity_bar(theme_name: str, stats: dict[str, Any]) -> str:
    """
    Compact architectural dossier plate directly under the animated hero GIF.
    Echoes ref 1/6 hollow outline typography + black label bar + yellow marker
    + ref 1/7 rotating singularity astrolabe ring.
    """
    c = THEMES[theme_name]
    w, h = 960, 174
    is_dark = theme_name == "dark"
    stars = stats["total_stars"]
    orig_repos = stats["public_original_repos"]
    top_langs = min(5, len(stats["languages"]))

    glow = (
        """
    <filter id="astroGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.6" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>"""
        if is_dark
        else """
    <filter id="astroGlow"><feMerge><feMergeNode in="SourceGraphic"/></feMerge></filter>"""
    )

    # Subtle starfield dots for dark mode (ref 7)
    stars_bg = ""
    if is_dark:
        pts = [
            (74, 34, 1.1), (190, 22, 0.9), (340, 44, 1.2), (490, 26, 0.8),
            (610, 38, 1.1), (780, 20, 1.0), (888, 42, 1.3), (120, 148, 0.9),
            (540, 152, 1.0), (695, 140, 1.2), (912, 134, 0.9),
        ]
        stars_bg = "".join(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["cyan"]}" opacity="0.45"/>'
            for x, y, r in pts
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="hZs-1 (@hZsFN) Foundation Operator Dossier">
  <defs>
    <pattern id="bpGrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="{c['grid']}" stroke-width="0.8"/>
    </pattern>
    <linearGradient id="singularityRing" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{c['cobalt']}"/>
      <stop offset="50%" stop-color="{c['violet']}"/>
      <stop offset="100%" stop-color="{c['cyan']}"/>
    </linearGradient>
    {glow}
  </defs>
  <style>
    .astro-spin {{
      transform-origin: 842px 94px;
      animation: spin 18s linear infinite;
    }}
    .astro-rev {{
      transform-origin: 842px 94px;
      animation: spinRev 28s linear infinite;
    }}
    .blink {{
      animation: blink 1.1s steps(2, start) infinite;
    }}
    @keyframes spin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    @keyframes spinRev {{ from {{ transform: rotate(360deg); }} to {{ transform: rotate(0deg); }} }}
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    @media (prefers-reduced-motion: reduce) {{
      .astro-spin, .astro-rev, .blink {{ animation: none; }}
    }}
  </style>

  <!-- Frame -->
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{c['bg']}" stroke="{c['border']}" stroke-width="1"/>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="5" fill="url(#bpGrid)"/>
  {stars_bg}
  {corner_brackets(w, h, c['border_hi'], pad=7, arm=9)}

  <!-- Giant Hollow Outline Watermark (Ref 1 & 6 Signature!) -->
  <text x="26" y="145" font-family="{FONT_MONO}" font-size="94" font-weight="800" letter-spacing="8"
        fill="none" stroke="{c['outline_text']}" stroke-width="1.3">NASCENCE</text>

  <!-- Top Foundation Stark Black Bar + Yellow Marker (Ref 1, 2, 6 Signature!) -->
  <rect x="26" y="18" width="388" height="20" fill="{c['bar_bg']}"/>
  <text x="36" y="31.5" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1.8" fill="{c['bar_fg']}">THE FOUNDATION // OPERATOR ARCHIVE // 01</text>
  <rect x="404" y="22" width="5" height="12" fill="{c['yellow']}"/>

  <text x="742" y="31.5" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="1.4" fill="{c['text_muted']}">VEC_LOCK [JLU · CS] → [ORIGIN_05 // ∞]</text>

  <!-- Primary Operator Identity -->
  <text x="28" y="88" font-family="{FONT_MONO}" font-size="38" font-weight="800" letter-spacing="1" fill="{c['text']}">{esc(DISPLAY_NAME)}</text>
  <text x="172" y="88" font-family="{FONT_MONO}" font-size="32" fill="{c['text_muted']}">//</text>
  <text x="220" y="88" font-family="{FONT_MONO}" font-size="34" font-weight="700" fill="{c['cobalt']}" filter="url(#astroGlow)">@{esc(USERNAME)}</text>
  <rect x="358" y="64" width="9" height="25" fill="{c['yellow']}" class="blink"/>

  <text x="28" y="116" font-family="{FONT_SANS}" font-size="14" font-weight="500" fill="{c['text_sub']}">写 HUD 界面、编排多智能体蜂群、给航展战机做 AI 选片。</text>

  <!-- Bottom Telemetry Strip + Barcode -->
  <line x1="26" y1="132" x2="742" y2="132" stroke="{c['border']}" stroke-width="1"/>
  <rect x="26" y="142" width="108" height="19" rx="2" fill="{c['cobalt_dim']}" stroke="{c['cobalt']}" stroke-width="0.9"/>
  <text x="80" y="155" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{c['cobalt']}">REPOS · {orig_repos:02d}</text>

  <rect x="142" y="142" width="112" height="19" rx="2" fill="{c['gold_dim']}" stroke="{c['gold']}" stroke-width="0.9"/>
  <text x="198" y="155" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{c['gold']}">★ STARS · {stars:02d}</text>

  <rect x="262" y="142" width="116" height="19" rx="2" fill="{c['violet_dim']}" stroke="{c['violet']}" stroke-width="0.9"/>
  <text x="320" y="155" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{c['violet']}">STACKS · 0{top_langs}</text>

  <rect x="386" y="142" width="124" height="19" rx="2" fill="{c['bg_pill']}" stroke="{c['border']}" stroke-width="0.9"/>
  <text x="448" y="155" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" fill="{c['text_sub']}">EST. 2020 · ONLINE</text>

  {barcode_svg(662, 143, 17, c['text_muted'], c['cobalt'])}

  <!-- Right Panel: Singularity Astrolabe & Clockwork Dial (Refs 1 & 7!) -->
  <line x1="756" y1="16" x2="756" y2="{h - 16}" stroke="{c['border']}" stroke-width="1" stroke-dasharray="3 3"/>
  <text x="842" y="28" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.5" letter-spacing="1.6" fill="{c['text_muted']}">ORIGIN_05 // HORIZON</text>

  <!-- Outer dashed clockwork ring -->
  <g class="astro-rev">
    <circle cx="842" cy="94" r="54" fill="none" stroke="{c['gold']}" stroke-width="1.2" stroke-dasharray="2 4" opacity="0.8"/>
    <circle cx="842" cy="94" r="46" fill="none" stroke="{c['cobalt']}" stroke-width="1" stroke-dasharray="14 6 4 6" opacity="0.75"/>
  </g>

  <!-- Rotating singularity ellipses -->
  <g class="astro-spin">
    <ellipse cx="842" cy="94" rx="50" ry="18" transform="rotate(-24 842 94)" fill="none" stroke="url(#singularityRing)" stroke-width="1.5"/>
    <ellipse cx="842" cy="94" rx="44" ry="14" transform="rotate(36 842 94)" fill="none" stroke="{c['cyan']}" stroke-width="1" opacity="0.75"/>
    <circle cx="892" cy="94" r="2.6" fill="{c['yellow']}"/>
  </g>

  <!-- Core event horizon -->
  <circle cx="842" cy="94" r="23" fill="{c['bar_bg_dark']}" stroke="url(#singularityRing)" stroke-width="2.2" filter="url(#astroGlow)"/>
  <!-- 4-point star pupil (Ref 7!) -->
  <path d="M842,81 L844.5,91.5 L855,94 L844.5,96.5 L842,107 L839.5,96.5 L829,94 L839.5,91.5 Z" fill="{c['yellow']}"/>
  <circle cx="842" cy="94" r="2.2" fill="#FFFFFF"/>

  <text x="842" y="160" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.5" letter-spacing="1.4" fill="{c['cobalt']}">SINGULARITY LOCK // ∞</text>
</svg>
"""


def render_mission_card(mission: dict[str, Any], theme_name: str, stars: int) -> str:
    c = THEMES[theme_name]
    w, h = 472, 178
    accent_key = mission["accent"]
    accent = c[accent_key]
    dim_map = {
        "cobalt": c["cobalt_dim"],
        "cyan": c["cyan_dim"],
        "violet": c["violet_dim"],
        "gold": c["gold_dim"],
    }
    accent_dim = dim_map.get(accent_key, c["cobalt_dim"])
    lang = mission["lang"]
    lang_color = LANG_COLORS.get(lang, LANG_COLORS["Other"])[theme_name]

    tags_svg = []
    tx = max(106, int(42 + len(lang) * 7.6 + 14))
    for tag in mission["tags"]:
        tw = max(46, int(len(tag) * 6.8 + 15))
        tags_svg.append(
            f'<g transform="translate({tx}, 139)">'
            f'<rect width="{tw}" height="20" rx="2.5" fill="{c["bg_pill"]}" stroke="{c["border"]}" stroke-width="0.9"/>'
            f'<text x="{tw/2:.1f}" y="13.5" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="9.3" fill="{c["text_sub"]}">{esc(tag)}</text>'
            f"</g>"
        )
        tx += tw + 6

    star_display = f"★ {stars}" if stars > 0 else "ACTIVE"
    star_fg = c["gold"] if stars > 0 else c["cobalt"]
    star_bg = c["gold_dim"] if stars > 0 else c["cobalt_dim"]
    star_w = 58 if stars >= 10 or stars == 0 else 50

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(mission['title'])} repository card">
  <!-- Architectural Card Frame -->
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{c['bg_card']}" stroke="{c['border']}" stroke-width="1"/>

  <!-- Left Blueprint Vertical Edge Accent -->
  <rect x="0.5" y="0.5" width="4" height="{h - 1}" rx="2" fill="{accent}"/>

  <!-- Giant Hollow Index Watermark (Ref 6 "05" motif) -->
  <text x="352" y="122" font-family="{FONT_MONO}" font-size="68" font-weight="800"
        fill="none" stroke="{c['outline_text']}" stroke-width="1.2">{esc(mission['num'])}</text>

  <!-- Top Foundation High-Contrast Label Bar + Yellow Dot -->
  <rect x="18" y="16" width="154" height="19" fill="{c['bar_bg']}"/>
  <text x="26" y="29" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" letter-spacing="1.4" fill="{c['bar_fg']}">{esc(mission['code'])}</text>
  <rect x="163" y="20" width="4" height="11" fill="{c['yellow']}"/>

  <rect x="178" y="16" width="{len(mission['badge']) * 6.8 + 16:.0f}" height="19" fill="{accent_dim}" stroke="{accent}" stroke-width="0.8"/>
  <text x="{178 + (len(mission['badge']) * 6.8 + 16)/2:.1f}" y="29" text-anchor="middle" font-family="{FONT_MONO}" font-size="9" font-weight="700" letter-spacing="1" fill="{accent}">{esc(mission['badge'])}</text>

  <!-- Mission Vector Icon -->
  {mission_icon(mission['icon'], accent, accent_dim, c['text_muted'])}

  <!-- Repo Title -->
  <text x="20" y="68" font-family="{FONT_MONO}" font-size="20" font-weight="800" fill="{c['text']}">{esc(mission['title'])}</text>

  <!-- 2-line Description -->
  <text x="20" y="95" font-family="{FONT_SANS}" font-size="12.5" font-weight="500" fill="{c['text_sub']}">{esc(mission['line1'])}</text>
  <text x="20" y="115" font-family="{FONT_SANS}" font-size="12" fill="{c['text_muted']}">{esc(mission['line2'])}</text>

  <!-- Divider -->
  <line x1="20" y1="130" x2="{w - 20}" y2="130" stroke="{c['border']}" stroke-width="0.9"/>

  <!-- Footer -->
  <circle cx="26" cy="149" r="4.3" fill="{lang_color}"/>
  <text x="37" y="153" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{c['text']}">{esc(lang)}</text>

  {"".join(tags_svg)}

  <g transform="translate({w - 20 - star_w}, 138)">
    <rect width="{star_w}" height="22" rx="2.5" fill="{star_bg}" stroke="{star_fg}" stroke-width="0.9"/>
    <text x="{star_w/2:.1f}" y="14.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{star_fg}">{esc(star_display)}</text>
  </g>
</svg>
"""


def render_telemetry(theme_name: str, stats: dict[str, Any]) -> str:
    """Architectural monograph bottom-sheet style telemetry (Ref 2 FIG.01 + DWG REV.05)."""
    c = THEMES[theme_name]
    w, h = 960, 232
    langs: list[tuple[str, int]] = stats["languages"]
    total_bytes = sum(v for _, v in langs) or 1

    bar_x = 30.0
    bar_w = 420.0
    bar_y = 74
    bar_h = 12
    segments = []
    cur_x = bar_x
    for idx, (lname, lbytes) in enumerate(langs):
        frac = lbytes / total_bytes
        seg_w = max(4.0, bar_w * frac)
        if idx == len(langs) - 1:
            seg_w = max(4.0, (bar_x + bar_w) - cur_x)
        color = LANG_COLORS.get(lname, LANG_COLORS["Other"])[theme_name]
        segments.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{color}"/>'
        )
        cur_x += seg_w

    legend_svg = []
    for i, (lname, lbytes) in enumerate(langs[:6]):
        col = i % 2
        row = i // 2
        lx = 32 + col * 214
        ly = 114 + row * 33
        pct = lbytes / total_bytes * 100
        color = LANG_COLORS.get(lname, LANG_COLORS["Other"])[theme_name]
        legend_svg.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<rect x="0" y="-8" width="8" height="8" rx="1.5" fill="{color}"/>'
            f'<text x="15" y="0" font-family="{FONT_MONO}" font-size="12" font-weight="700" fill="{c["text"]}">{esc(lname)}</text>'
            f'<text x="194" y="0" text-anchor="end" font-family="{FONT_MONO}" font-size="11.5" fill="{c["text_sub"]}">{pct:4.1f}%</text>'
            f'<rect x="15" y="7" width="179" height="3" fill="{c["track"]}"/>'
            f'<rect x="15" y="7" width="{max(4.0, 179 * (lbytes / total_bytes)):.1f}" height="3" fill="{color}"/>'
            f"</g>"
        )

    loadout = [
        ("AGENTS", c["gold"], ["DeepSeek Harness", "Cordis", "Multi-Agent Swarm"]),
        ("SYSTEMS", c["cobalt"], ["Rust 2024", "Win32 / ETW", "Python", "Kotlin"]),
        ("UI / 3D", c["cyan"], ["Flet HUD", "Three.js", "WebGL", "Compose"]),
        ("VISION", c["violet"], ["YOLO11-seg", "CLIP", "Sony .ARW", "LibRaw"]),
    ]
    loadout_svg = []
    for r_idx, (cat, cat_col, items) in enumerate(loadout):
        ry = 76 + r_idx * 34
        loadout_svg.append(
            f'<text x="512" y="{ry + 14.5}" font-family="{FONT_MONO}" font-size="10.5" '
            f'font-weight="700" letter-spacing="1.2" fill="{cat_col}">{esc(cat)}</text>'
        )
        ix = 590
        for item in items:
            iw = max(56, int(len(item) * 6.8 + 18))
            loadout_svg.append(
                f'<g transform="translate({ix}, {ry})">'
                f'<rect width="{iw}" height="22" rx="2.5" fill="{c["bg_pill"]}" stroke="{c["border"]}" stroke-width="0.9"/>'
                f'<text x="{iw/2:.1f}" y="14.5" text-anchor="middle" font-family="{FONT_MONO}" '
                f'font-size="10.2" fill="{c["text"]}">{esc(item)}</text>'
                f"</g>"
            )
            ix += iw + 7

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Language Telemetry and Architectural Loadout">
  <defs>
    <clipPath id="barClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="2"/>
    </clipPath>
  </defs>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{c['bg_card']}" stroke="{c['border']}" stroke-width="1"/>
  {corner_brackets(w, h, c['border_hi'], pad=7, arm=8)}

  <!-- Center Blueprint Rule -->
  <line x1="482" y1="18" x2="482" y2="{h - 18}" stroke="{c['border']}" stroke-width="1" stroke-dasharray="3 3"/>

  <!-- Left Panel Header Bar (Ref 2 FIG.01) -->
  <rect x="30" y="22" width="230" height="20" fill="{c['bar_bg']}"/>
  <text x="39" y="35.5" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1.5" fill="{c['bar_fg']}">FIG.01 // LANGUAGE RATIO</text>
  <rect x="251" y="26" width="4" height="12" fill="{c['yellow']}"/>
  <text x="450" y="35.5" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="1" fill="{c['text_muted']}">PUBLIC ORIGINAL REPOS</text>
  <line x1="30" y1="52" x2="450" y2="52" stroke="{c['border']}" stroke-width="0.9"/>

  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="2" fill="{c['track']}"/>
  <g clip-path="url(#barClip)">
    {"".join(segments)}
  </g>
  {"".join(legend_svg)}

  <!-- Right Panel Header Bar (Ref 2 DWG REV.05) -->
  <rect x="512" y="22" width="218" height="20" fill="{c['cobalt']}"/>
  <text x="521" y="35.5" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1.5" fill="#FFFFFF">DWG.02 // STACK LOADOUT</text>
  <text x="930" y="35.5" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="1" fill="{c['text_muted']}">SYNC · {esc(stamp)}</text>
  <line x1="512" y1="52" x2="930" y2="52" stroke="{c['border']}" stroke-width="0.9"/>

  {"".join(loadout_svg)}
</svg>
"""


def render_footer(theme_name: str) -> str:
    """Ref 2 bottom bar homage: stark black strip + elevation + yellow end block."""
    c = THEMES[theme_name]
    w, h = 960, 54
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Foundation Archive Footer">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{c['bg']}" stroke="{c['border']}" stroke-width="1"/>
  {corner_brackets(w, h, c['border_hi'], pad=6, arm=6)}

  <rect x="24" y="16" width="548" height="22" fill="{c['bar_bg']}"/>
  <text x="36" y="30.5" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" letter-spacing="1.6" fill="{c['bar_fg']}">NIGHTY NIGHT, OBSCURE UNIVERSE // hZs-1 // ELEVATION 1:1000 // ∞</text>
  <rect x="562" y="20" width="5" height="14" fill="{c['yellow']}"/>

  {barcode_svg(600, 18, 18, c['text_muted'], c['cobalt'])}

  <text x="936" y="30.5" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="1.4" fill="{c['text_muted']}">DUAL-THEME ARCHIVE · AUTO-SYNCED</text>
</svg>
"""


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    stats = fetch_live_stats()
    repo_stars: dict[str, int] = stats.get("repo_stars", {})

    generated: list[Path] = []
    for theme in ("dark", "light"):
        p_id = ASSETS_DIR / f"identity-bar-{theme}.svg"
        p_id.write_text(render_identity_bar(theme, stats), encoding="utf-8")
        generated.append(p_id)

        for mission in PINNED_MISSIONS:
            s_count = int(repo_stars.get(mission["repo"], 0))
            p_card = ASSETS_DIR / f"card-{mission['repo']}-{theme}.svg"
            p_card.write_text(render_mission_card(mission, theme, s_count), encoding="utf-8")
            generated.append(p_card)

        p_tel = ASSETS_DIR / f"telemetry-{theme}.svg"
        p_tel.write_text(render_telemetry(theme, stats), encoding="utf-8")
        generated.append(p_tel)

        p_foot = ASSETS_DIR / f"footer-{theme}.svg"
        p_foot.write_text(render_footer(theme), encoding="utf-8")
        generated.append(p_foot)

    print(
        f"Generated {len(generated)} Foundation-style SVG assets in {ASSETS_DIR} "
        f"(repos={stats['public_original_repos']}, stars={stats['total_stars']})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
