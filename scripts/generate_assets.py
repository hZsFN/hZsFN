#!/usr/bin/env python3
"""
Dual-theme Tactical HUD x Anime Profile SVG Generator for @hZsFN (hZs-1).

Generates dark & light theme SVG assets hosted directly in the repository:
  - assets/hero-{dark,light}.svg
  - assets/card-{repo}-{dark,light}.svg  (6 pinned featured missions)
  - assets/telemetry-{dark,light}.svg
  - assets/footer-{dark,light}.svg

Can run with live GitHub REST API data (via GITHUB_TOKEN / gh CLI / public API)
or fall back gracefully to cached snapshot metrics.
"""

from __future__ import annotations

import html
import json
import os
import subprocess
import sys
import urllib.error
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

# Palette: Arknights Ceobe (amber gold + magenta iris) x Avionics HUD (electric cyan)
THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0A0F14",
        "bg_card": "#0D131A",
        "bg_panel": "#080C11",
        "bg_pill": "#131C26",
        "border": "#1D2B38",
        "border_hi": "#294052",
        "grid": "#131D27",
        "cross": "#33556B",
        "text": "#F1F5F9",
        "text_sub": "#94A3B8",
        "text_muted": "#5C7085",
        "cyan": "#22D3EE",
        "cyan_dim": "#0E3A47",
        "amber": "#F5A623",
        "amber_dim": "#3B280D",
        "magenta": "#F43F8E",
        "magenta_dim": "#3B1228",
        "green": "#10B981",
        "green_dim": "#0C3327",
        "rust": "#F97316",
        "blue": "#38BDF8",
        "track": "#16202B",
    },
    "light": {
        "bg": "#F8FAFC",
        "bg_card": "#FFFFFF",
        "bg_panel": "#F1F5F9",
        "bg_pill": "#EFF4F8",
        "border": "#D4DEE8",
        "border_hi": "#94AFC7",
        "grid": "#E6EEF5",
        "cross": "#8BA5BC",
        "text": "#0F172A",
        "text_sub": "#475569",
        "text_muted": "#7C90A6",
        "cyan": "#0284C7",
        "cyan_dim": "#E0F2FE",
        "amber": "#D97706",
        "amber_dim": "#FEF3C7",
        "magenta": "#DB2777",
        "magenta_dim": "#FCE7F3",
        "green": "#059669",
        "green_dim": "#D1FAE5",
        "rust": "#EA580C",
        "blue": "#2563EB",
        "track": "#E2E8F0",
    },
}

LANG_COLORS: dict[str, dict[str, str]] = {
    "Python": {"dark": "#38BDF8", "light": "#0284C7"},
    "JavaScript": {"dark": "#F5A623", "light": "#D97706"},
    "TypeScript": {"dark": "#60A5FA", "light": "#2563EB"},
    "Rust": {"dark": "#FB923C", "light": "#EA580C"},
    "HTML": {"dark": "#F43F8E", "light": "#DB2777"},
    "Dart": {"dark": "#2DD4BF", "light": "#0D9488"},
    "Kotlin": {"dark": "#A78BFA", "light": "#7C3AED"},
    "C": {"dark": "#94A3B8", "light": "#64748B"},
    "Other": {"dark": "#64748B", "light": "#94A3B8"},
}

PINNED_MISSIONS: list[dict[str, Any]] = [
    {
        "repo": "jlu-drcom-ng",
        "code": "MISSION 01",
        "badge": "FLAGSHIP · HUD",
        "accent": "cyan",
        "icon": "hud",
        "title": "jlu-drcom-ng",
        "line1": "吉大校园网 Dr.COM 认证客户端 · Python + Flet HUD 面板",
        "line2": "278KB 原生核心、端口冲突自愈、错误码说人话、离线打包",
        "lang": "Python",
        "tags": ["Flet HUD", "Dr.COM", "Win32"],
    },
    {
        "repo": "dsh-default-model-lock",
        "code": "MISSION 02",
        "badge": "DSH PLUGIN",
        "accent": "amber",
        "icon": "lock",
        "title": "dsh-default-model-lock",
        "line1": "DeepSeek Harness 全局默认模型锁定插件",
        "line2": "会话内自由切换模型不再污染全局默认，完整保留推理档位",
        "lang": "JavaScript",
        "tags": ["Cordis", "DSH", "Model Lock"],
    },
    {
        "repo": "aero-cull",
        "code": "MISSION 03",
        "badge": "AVIATION · CV",
        "accent": "blue",
        "icon": "jet",
        "title": "aero-cull",
        "line1": "索尼 .ARW 航空摄影高速本地 AI 选片工作台",
        "line2": "YOLO11-seg 轮廓测锐 + CLIP 机翼水汽涡识别 + .xmp 联动",
        "lang": "Python",
        "tags": ["YOLO11", "CLIP", "FastRawViewer"],
    },
    {
        "repo": "dsh-swarm",
        "code": "MISSION 04",
        "badge": "MULTI-AGENT",
        "accent": "amber",
        "icon": "swarm",
        "title": "dsh-swarm",
        "line1": "DeepSeek Harness 多智能体蜂群协作编排插件",
        "line2": "共享留言板、git worktree 隔离、停滞看门狗与中文总览 UI",
        "lang": "JavaScript",
        "tags": ["Swarm", "Worktree", "Watchdog"],
    },
    {
        "repo": "lava-city",
        "code": "MISSION 05",
        "badge": "3D ACTION",
        "accent": "magenta",
        "icon": "spire",
        "title": "lava-city",
        "line1": "熔心孤塔 · Molten Heart Spire（第一人称塔防 × Boss 战）",
        "line2": "纯 Three.js 驱动 · TRAE on Campus @ 吉林大学 第21号世界",
        "lang": "HTML",
        "tags": ["Three.js", "WebGL", "Hackathon"],
    },
    {
        "repo": "we-exec-guard",
        "code": "MISSION 06",
        "badge": "RUST · GUARD",
        "accent": "rust",
        "icon": "shield",
        "title": "we-exec-guard",
        "line1": "Wallpaper Engine 可执行文件探测与实时拦截防护工具",
        "line2": "Rust + Win32 原生 UI · NTFS ACL + ETW 无驱动双层阻断",
        "lang": "Rust",
        "tags": ["Rust 2024", "ETW", "NTFS ACL"],
    },
]

# Fallback snapshot (updated automatically when API is reachable)
FALLBACK_STATS: dict[str, Any] = {
    "public_original_repos": 14,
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
    """Fetch public original repo stats via GitHub API or gh CLI."""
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
    repo_stars = {
        r["name"]: int(r.get("stargazers_count", 0))
        for r in pub_orig
    }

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


def corner_crosshairs(w: int, h: int, color: str, pad: int = 16, arm: int = 7) -> str:
    pts = [(pad, pad), (w - pad, pad), (pad, h - pad), (w - pad, h - pad)]
    lines = []
    for x, y in pts:
        lines.append(
            f'<path d="M{x - arm},{y} H{x + arm} M{x},{y - arm} V{y + arm}" '
            f'stroke="{color}" stroke-width="1" stroke-linecap="square"/>'
        )
    return "\n  ".join(lines)


def mission_icon(icon_type: str, accent: str, accent_dim: str, muted: str) -> str:
    """Clean 36x36 tactical vector emblems for each mission card."""
    if icon_type == "hud":
        # Concentric HUD reticle (homage to jlu-drcom-ng)
        return f"""
    <g transform="translate(410, 26)">
      <circle cx="18" cy="18" r="16" fill="{accent_dim}" stroke="{accent}" stroke-width="1" stroke-dasharray="3 3" opacity="0.9"/>
      <polygon points="18,6 30,18 18,30 6,18" fill="none" stroke="{accent}" stroke-width="1.3"/>
      <line x1="2" y1="18" x2="10" y2="18" stroke="{accent}" stroke-width="1"/>
      <line x1="26" y1="18" x2="34" y2="18" stroke="{accent}" stroke-width="1"/>
      <line x1="18" y1="2" x2="18" y2="10" stroke="{accent}" stroke-width="1"/>
      <line x1="18" y1="26" x2="18" y2="34" stroke="{accent}" stroke-width="1"/>
      <circle cx="18" cy="18" r="2.6" fill="{accent}"/>
    </g>"""
    if icon_type == "lock":
        # Chip + padlock pin
        return f"""
    <g transform="translate(410, 26)">
      <rect x="3" y="3" width="30" height="30" rx="6" fill="{accent_dim}" stroke="{accent}" stroke-width="1" opacity="0.9"/>
      <path d="M13,16 V13 A5,5 0 0,1 23,13 V16" fill="none" stroke="{accent}" stroke-width="1.6" stroke-linecap="round"/>
      <rect x="11" y="16" width="14" height="11" rx="2.2" fill="none" stroke="{accent}" stroke-width="1.5"/>
      <circle cx="18" cy="21" r="1.7" fill="{accent}"/>
      <line x1="18" y1="22.5" x2="18" y2="24.5" stroke="{accent}" stroke-width="1.4" stroke-linecap="round"/>
    </g>"""
    if icon_type == "jet":
        # Swept-wing jet silhouette inside viewfinder brackets
        return f"""
    <g transform="translate(410, 26)">
      <rect x="3" y="3" width="30" height="30" rx="6" fill="{accent_dim}" stroke="{accent}" stroke-width="1" opacity="0.9"/>
      <path d="M7,11 V7 H11 M25,7 H29 V11 M7,25 V29 H11 M25,29 H29 V25" fill="none" stroke="{muted}" stroke-width="1.1"/>
      <path d="M18,7 L20.2,15 L29,21 L29,23 L20.2,20.5 L19.6,25.5 L23,27.5 L23,29 L18,27.6 L13,29 L13,27.5 L16.4,25.5 L15.8,20.5 L7,23 L7,21 L15.8,15 Z" fill="{accent}"/>
    </g>"""
    if icon_type == "swarm":
        # Multi-agent connected hexagonal nodes
        return f"""
    <g transform="translate(410, 26)">
      <rect x="3" y="3" width="30" height="30" rx="6" fill="{accent_dim}" stroke="{accent}" stroke-width="1" opacity="0.9"/>
      <line x1="18" y1="10" x2="11" y2="22" stroke="{accent}" stroke-width="1.2" opacity="0.75"/>
      <line x1="18" y1="10" x2="25" y2="22" stroke="{accent}" stroke-width="1.2" opacity="0.75"/>
      <line x1="11" y1="22" x2="25" y2="22" stroke="{accent}" stroke-width="1.2" opacity="0.75"/>
      <line x1="18" y1="10" x2="18" y2="18.5" stroke="{accent}" stroke-width="1.2"/>
      <circle cx="18" cy="10" r="3.2" fill="{accent}"/>
      <circle cx="11" cy="23" r="2.8" fill="none" stroke="{accent}" stroke-width="1.5"/>
      <circle cx="25" cy="23" r="2.8" fill="none" stroke="{accent}" stroke-width="1.5"/>
      <circle cx="18" cy="19" r="2.2" fill="{accent}"/>
    </g>"""
    if icon_type == "spire":
        # Molten spire tower + lava ring
        return f"""
    <g transform="translate(410, 26)">
      <rect x="3" y="3" width="30" height="30" rx="6" fill="{accent_dim}" stroke="{accent}" stroke-width="1" opacity="0.9"/>
      <polygon points="18,7 22,15 20.5,27 15.5,27 14,15" fill="none" stroke="{accent}" stroke-width="1.5" stroke-linejoin="round"/>
      <circle cx="18" cy="14" r="2" fill="{accent}"/>
      <path d="M8,28 Q13,24.5 18,28 Q23,31.5 28,28" fill="none" stroke="{accent}" stroke-width="1.3" stroke-linecap="round"/>
    </g>"""
    # shield (we-exec-guard)
    return f"""
    <g transform="translate(410, 26)">
      <rect x="3" y="3" width="30" height="30" rx="6" fill="{accent_dim}" stroke="{accent}" stroke-width="1" opacity="0.9"/>
      <path d="M18,7 L27,11 V18.5 C27,23.8 23.1,27.6 18,29.5 C12.9,27.6 9,23.8 9,18.5 V11 Z" fill="none" stroke="{accent}" stroke-width="1.5" stroke-linejoin="round"/>
      <path d="M14.2,18.5 L16.8,21.2 L22.2,15.4" fill="none" stroke="{accent}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
    </g>"""


def render_hero(theme_name: str, stats: dict[str, Any]) -> str:
    c = THEMES[theme_name]
    w, h = 960, 326
    stars = stats["total_stars"]
    orig_repos = stats["public_original_repos"]
    top_lang_count = min(5, len(stats["languages"]))
    is_dark = theme_name == "dark"
    glow_filter = (
        """
    <filter id="cyanGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="3.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <filter id="amberGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>"""
        if is_dark
        else """
    <filter id="cyanGlow"><feMerge><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <filter id="amberGlow"><feMerge><feMergeNode in="SourceGraphic"/></feMerge></filter>"""
    )

    pills = [
        ("PYTHON", c["cyan"], c["cyan_dim"]),
        ("RUST", c["rust"], c["amber_dim"]),
        ("JS / TS", c["amber"], c["amber_dim"]),
        ("FLET HUD", c["cyan"], c["cyan_dim"]),
        ("THREE.JS", c["magenta"], c["magenta_dim"]),
        ("⚡ 哈基米", c["magenta"], c["magenta_dim"]),
    ]
    pill_svgs = []
    px = 46
    for label, fg, bg in pills:
        pw = max(62, int(len(label) * 7.6 + 22))
        if "哈基米" in label:
            pw = 88
        pill_svgs.append(
            f'<g transform="translate({px}, 270)">'
            f'<rect width="{pw}" height="24" rx="4" fill="{bg}" stroke="{fg}" stroke-width="0.9" stroke-opacity="0.55"/>'
            f'<text x="{pw/2:.1f}" y="15.8" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="10.5" font-weight="600" letter-spacing="0.6" fill="{fg}">{esc(label)}</text>'
            f"</g>"
        )
        px += pw + 8

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="hZs-1 (@hZsFN) Tactical HUD Profile Header">
  <defs>
    <pattern id="hudGrid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{c['grid']}" stroke-width="0.8"/>
    </pattern>
    <linearGradient id="accentBar" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{c['cyan']}"/>
      <stop offset="55%" stop-color="{c['amber']}"/>
      <stop offset="100%" stop-color="{c['magenta']}"/>
    </linearGradient>
    <linearGradient id="radarSweep" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{c['cyan']}" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="{c['cyan']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="earGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{c['amber']}"/>
      <stop offset="100%" stop-color="{c['magenta']}" stop-opacity="0.85"/>
    </linearGradient>
    {glow_filter}
  </defs>
  <style>
    .radar-spin {{
      transform-origin: 760px 136px;
      animation: spin 14s linear infinite;
    }}
    .ring-counter {{
      transform-origin: 760px 136px;
      animation: spinReverse 28s linear infinite;
    }}
    .pulse-dot {{
      animation: pulse 2.4s ease-in-out infinite;
    }}
    .blink-cursor {{
      animation: blink 1.1s steps(2, start) infinite;
    }}
    @keyframes spin {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes spinReverse {{
      from {{ transform: rotate(360deg); }}
      to {{ transform: rotate(0deg); }}
    }}
    @keyframes pulse {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.35; }}
    }}
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .radar-spin, .ring-counter, .pulse-dot, .blink-cursor {{ animation: none; }}
    }}
  </style>

  <!-- Base Frame -->
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="{c['bg']}" stroke="{c['border']}" stroke-width="1"/>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="11" fill="url(#hudGrid)"/>

  <!-- Top chromatic tactical trim -->
  <rect x="46" y="1" width="220" height="2.5" rx="1.25" fill="url(#accentBar)"/>

  <!-- Corner crosshairs (homage to jlu-drcom-ng HUD) -->
  {corner_crosshairs(w, h, c['cross'], pad=18, arm=7)}

  <!-- Top Telemetry Bar -->
  <polygon points="46,24 50,28 46,32 42,28" fill="{c['cyan']}"/>
  <text x="58" y="31.5" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" letter-spacing="2.2" fill="{c['text_sub']}">OPERATOR DOSSIER // hZsFN</text>
  <text x="914" y="31.5" text-anchor="end" font-family="{FONT_MONO}" font-size="10" letter-spacing="1.6" fill="{c['text_muted']}">JLU · UNIT-01 · 観測中 · EST. 2020</text>
  <line x1="42" y1="43" x2="918" y2="43" stroke="{c['border']}" stroke-width="1"/>

  <!-- Left Content Column -->
  <g>
    <!-- Anime x Geek sub-tag -->
    <polygon points="46,66 49.5,69.5 46,73 42.5,69.5" fill="{c['amber']}"/>
    <text x="58" y="73" font-family="{FONT_SANS}" font-size="12" font-weight="600" letter-spacing="1.4" fill="{c['amber']}">吉林大学 · 极客工坊 × 二次元战术终端</text>

    <!-- Primary Title -->
    <text x="44" y="122" font-family="{FONT_MONO}" font-size="40" font-weight="800" letter-spacing="1" fill="{c['text']}">{esc(DISPLAY_NAME)}</text>
    <text x="192" y="122" font-family="{FONT_MONO}" font-size="34" font-weight="400" fill="{c['text_muted']}">//</text>
    <text x="242" y="122" font-family="{FONT_MONO}" font-size="36" font-weight="700" letter-spacing="0.5" fill="{c['cyan']}" filter="url(#cyanGlow)">@{esc(USERNAME)}</text>
    <rect x="384" y="96" width="9" height="27" rx="1.5" fill="{c['magenta']}" class="blink-cursor"/>

    <!-- Tagline -->
    <text x="46" y="151" font-family="{FONT_SANS}" font-size="14.5" font-weight="500" fill="{c['text_sub']}">写 HUD 界面、编排多智能体蜂群、给航展战机做 AI 选片。</text>

    <!-- 3 Structured Feature Bullets -->
    <g font-family="{FONT_SANS}">
      <text x="46" y="185" font-family="{FONT_MONO}" font-size="12" fill="{c['cyan']}">+</text>
      <text x="62" y="185" font-size="13" font-weight="600" fill="{c['text']}">AI Agent 工具链与多智能体编排</text>
      <text x="268" y="185" font-family="{FONT_MONO}" font-size="11" fill="{c['text_muted']}">DeepSeek Harness · Swarm · Model Lock</text>

      <text x="46" y="213" font-family="{FONT_MONO}" font-size="12" fill="{c['amber']}">+</text>
      <text x="62" y="213" font-size="13" font-weight="600" fill="{c['text']}">原生系统工具与 HUD 交互面板</text>
      <text x="268" y="213" font-family="{FONT_MONO}" font-size="11" fill="{c['text_muted']}">Python · Rust · Win32/ETW · Android</text>

      <text x="46" y="241" font-family="{FONT_MONO}" font-size="12" fill="{c['magenta']}">+</text>
      <text x="62" y="241" font-size="13" font-weight="600" fill="{c['text']}">航空摄影 AI 选片与 3D 动作实验</text>
      <text x="268" y="241" font-family="{FONT_MONO}" font-size="11" fill="{c['text_muted']}">Sony .ARW · YOLO/CLIP · Three.js</text>
    </g>

    <!-- Bottom Tech Pills -->
    {"".join(pill_svgs)}
  </g>

  <!-- Right Tactical HUD Panel (Avionics Reticle + Ceobe Perro-Ear Crest) -->
  <g>
    <rect x="606" y="56" width="312" height="248" rx="8" fill="{c['bg_panel']}" stroke="{c['border']}" stroke-width="1"/>
    <!-- Subtle inner corner ticks -->
    <path d="M614,64 H624 M614,64 V74 M910,64 H900 M910,64 V74 M614,296 H624 M614,296 V286 M910,296 H900 M910,296 V286"
          stroke="{c['border_hi']}" stroke-width="1.2" fill="none"/>

    <text x="762" y="75" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="2.4" fill="{c['text_muted']}">TACTICAL CORE // PERRO-01</text>

    <!-- Outer static arc & horizon lines -->
    <path d="M 684,136 A 76,76 0 0,0 836,136" fill="none" stroke="{c['cyan']}" stroke-width="1" stroke-opacity="0.45"/>
    <line x1="636" y1="136" x2="696" y2="136" stroke="{c['cyan']}" stroke-width="1" stroke-opacity="0.55"/>
    <line x1="824" y1="136" x2="884" y2="136" stroke="{c['cyan']}" stroke-width="1" stroke-opacity="0.55"/>

    <!-- Rotating dashed telemetry ring -->
    <g class="ring-counter">
      <circle cx="760" cy="136" r="60" fill="none" stroke="{c['border_hi']}" stroke-width="1" stroke-dasharray="2 5"/>
      <circle cx="760" cy="136" r="47" fill="none" stroke="{c['cyan']}" stroke-width="0.9" stroke-dasharray="14 8 4 8" stroke-opacity="0.5"/>
    </g>

    <!-- Rotating radar sweep sector -->
    <g class="radar-spin">
      <path d="M760,136 L760,82 A54,54 0 0,1 807,109 Z" fill="url(#radarSweep)"/>
      <line x1="760" y1="136" x2="760" y2="82" stroke="{c['cyan']}" stroke-width="1.2" stroke-opacity="0.75"/>
      <circle cx="760" cy="82" r="2.2" fill="{c['cyan']}"/>
    </g>

    <!-- Center Emblem: Anime Ceobe Perro Ears + Avionics Diamond Core -->
    <g transform="translate(760, 136)">
      <!-- Left & Right tactical fox/perro ears silhouette -->
      <path d="M-24,-10 L-33,-38 L-10,-22 Z" fill="{c['amber_dim']}" stroke="url(#earGrad)" stroke-width="1.8" stroke-linejoin="round" filter="url(#amberGlow)"/>
      <path d="M-22,-15 L-28,-31 L-15,-21 Z" fill="{c['magenta']}" fill-opacity="0.42"/>
      <path d="M24,-10 L33,-38 L10,-22 Z" fill="{c['amber_dim']}" stroke="url(#earGrad)" stroke-width="1.8" stroke-linejoin="round" filter="url(#amberGlow)"/>
      <path d="M22,-15 L28,-31 L15,-21 Z" fill="{c['magenta']}" fill-opacity="0.42"/>

      <!-- Outer HUD diamond -->
      <polygon points="0,-24 24,0 0,24 -24,0" fill="{c['bg']}" stroke="{c['cyan']}" stroke-width="1.5" filter="url(#cyanGlow)"/>
      <!-- Inner diamond -->
      <polygon points="0,-14 14,0 0,14 -14,0" fill="none" stroke="{c['amber']}" stroke-width="1" stroke-opacity="0.9"/>
      <!-- Cross ticks -->
      <line x1="-29" y1="0" x2="29" y2="0" stroke="{c['cyan']}" stroke-width="0.9" stroke-opacity="0.65"/>
      <line x1="0" y1="-29" x2="0" y2="29" stroke="{c['cyan']}" stroke-width="0.9" stroke-opacity="0.65"/>
      <!-- Magenta iris core -->
      <circle cx="0" cy="0" r="4.8" fill="{c['magenta']}"/>
      <circle cx="-1.5" cy="-1.5" r="1.4" fill="#FFFFFF" opacity="0.9"/>
    </g>

    <!-- Status Indicator -->
    <circle cx="718" cy="221" r="3.5" fill="{c['green']}" class="pulse-dot"/>
    <text x="728" y="224.5" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" letter-spacing="1.6" fill="{c['green']}">ONLINE</text>
    <line x1="781" y1="215" x2="781" y2="226" stroke="{c['border_hi']}" stroke-width="1"/>
    <text x="790" y="224.5" font-family="{FONT_MONO}" font-size="10.5" letter-spacing="1" fill="{c['text_sub']}">稼働中</text>

    <!-- Bottom 3 Telemetry Metrics -->
    <line x1="624" y1="238" x2="900" y2="238" stroke="{c['border']}" stroke-width="1"/>

    <g text-anchor="middle">
      <text x="668" y="256" font-family="{FONT_MONO}" font-size="9" letter-spacing="1" fill="{c['text_muted']}">ORIG REPOS</text>
      <text x="668" y="284" font-family="{FONT_MONO}" font-size="22" font-weight="700" fill="{c['text']}">{orig_repos}</text>

      <line x1="715" y1="248" x2="715" y2="288" stroke="{c['border']}" stroke-width="1"/>

      <text x="762" y="256" font-family="{FONT_MONO}" font-size="9" letter-spacing="1" fill="{c['text_muted']}">TOTAL STARS</text>
      <text x="762" y="284" font-family="{FONT_MONO}" font-size="22" font-weight="700" fill="{c['amber']}">{stars}</text>

      <line x1="809" y1="248" x2="809" y2="288" stroke="{c['border']}" stroke-width="1"/>

      <text x="856" y="256" font-family="{FONT_MONO}" font-size="9" letter-spacing="1" fill="{c['text_muted']}">CORE STACKS</text>
      <text x="856" y="284" font-family="{FONT_MONO}" font-size="22" font-weight="700" fill="{c['cyan']}">{top_lang_count}</text>
    </g>
  </g>
</svg>
"""


def render_mission_card(mission: dict[str, Any], theme_name: str, stars: int) -> str:
    c = THEMES[theme_name]
    w, h = 472, 178
    accent_key = mission["accent"]
    accent = c[accent_key]
    dim_map = {
        "cyan": c["cyan_dim"],
        "amber": c["amber_dim"],
        "magenta": c["magenta_dim"],
        "rust": c["amber_dim"],
        "blue": c["cyan_dim"],
    }
    accent_dim = dim_map.get(accent_key, c["cyan_dim"])
    lang = mission["lang"]
    lang_color = LANG_COLORS.get(lang, LANG_COLORS["Other"])[theme_name]

    # Build small tags on bottom-left after language indicator (dynamic gap)
    tags_svg = []
    tx = max(106, int(42 + len(lang) * 7.6 + 16))
    for tag in mission["tags"]:
        tw = max(48, int(len(tag) * 6.8 + 16))
        tags_svg.append(
            f'<g transform="translate({tx}, 137)">'
            f'<rect width="{tw}" height="20" rx="4" fill="{c["bg_pill"]}" stroke="{c["border"]}" stroke-width="0.9"/>'
            f'<text x="{tw/2:.1f}" y="13.5" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="9.5" fill="{c["text_sub"]}">{esc(tag)}</text>'
            f"</g>"
        )
        tx += tw + 6

    star_display = f"★ {stars}" if stars > 0 else "LIVE"
    star_fg = c["amber"] if stars > 0 else c["green"]
    star_bg = c["amber_dim"] if stars > 0 else c["green_dim"]
    star_w = 56 if stars >= 10 else 50

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(mission['title'])} repository card">
  <!-- Card Frame -->
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{c['bg_card']}" stroke="{c['border']}" stroke-width="1"/>

  <!-- Left Tactical Accent Strip -->
  <rect x="1" y="16" width="3" height="{h - 32}" rx="1.5" fill="{accent}"/>

  <!-- Subtle top-right corner bracket -->
  <path d="M{w - 18},10 H{w - 10} V18" fill="none" stroke="{c['border_hi']}" stroke-width="1.2"/>
  <path d="M18,{h - 10} H10 V{h - 18}" fill="none" stroke="{c['border_hi']}" stroke-width="1.2"/>

  <!-- Top Mission Header -->
  <polygon points="24,25 27.5,28.5 24,32 20.5,28.5" fill="{accent}"/>
  <text x="34" y="32" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="1.6" fill="{c['text_muted']}">{esc(mission['code'])}</text>
  <rect x="122" y="20" width="{len(mission['badge']) * 6.8 + 16:.0f}" height="17" rx="3.5" fill="{accent_dim}"/>
  <text x="{122 + (len(mission['badge']) * 6.8 + 16)/2:.1f}" y="31.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9" font-weight="700" letter-spacing="1" fill="{accent}">{esc(mission['badge'])}</text>

  <!-- Mission Vector Icon -->
  {mission_icon(mission['icon'], accent, accent_dim, c['text_muted'])}

  <!-- Repo Title -->
  <text x="22" y="66" font-family="{FONT_MONO}" font-size="19.5" font-weight="700" fill="{c['text']}">{esc(mission['title'])}</text>

  <!-- 2-line Description -->
  <text x="22" y="94" font-family="{FONT_SANS}" font-size="12.5" font-weight="500" fill="{c['text_sub']}">{esc(mission['line1'])}</text>
  <text x="22" y="114" font-family="{FONT_SANS}" font-size="12" fill="{c['text_muted']}">{esc(mission['line2'])}</text>

  <!-- Divider -->
  <line x1="22" y1="128" x2="{w - 22}" y2="128" stroke="{c['border']}" stroke-width="0.9"/>

  <!-- Footer: Language + Tags + Stars -->
  <circle cx="28" cy="147" r="4.5" fill="{lang_color}"/>
  <text x="39" y="151" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{c['text']}">{esc(lang)}</text>

  {"".join(tags_svg)}

  <g transform="translate({w - 22 - star_w}, 136)">
    <rect width="{star_w}" height="22" rx="4.5" fill="{star_bg}" stroke="{star_fg}" stroke-width="0.8" stroke-opacity="0.5"/>
    <text x="{star_w/2:.1f}" y="14.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{star_fg}">{esc(star_display)}</text>
  </g>
</svg>
"""


def render_telemetry(theme_name: str, stats: dict[str, Any]) -> str:
    c = THEMES[theme_name]
    w, h = 960, 224
    langs: list[tuple[str, int]] = stats["languages"]
    total_bytes = sum(v for _, v in langs) or 1

    # Stacked language progress bar (left panel, x=34..450, width=416)
    bar_x = 34.0
    bar_w = 416.0
    bar_y = 76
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

    # Language legend (2 columns x 3 rows)
    legend_svg = []
    for i, (lname, lbytes) in enumerate(langs[:6]):
        col = i % 2
        row = i // 2
        lx = 36 + col * 214
        ly = 116 + row * 31
        pct = lbytes / total_bytes * 100
        color = LANG_COLORS.get(lname, LANG_COLORS["Other"])[theme_name]
        legend_svg.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<circle cx="5" cy="-4" r="4.2" fill="{color}"/>'
            f'<text x="16" y="0" font-family="{FONT_MONO}" font-size="12" font-weight="600" fill="{c["text"]}">{esc(lname)}</text>'
            f'<text x="192" y="0" text-anchor="end" font-family="{FONT_MONO}" font-size="11.5" fill="{c["text_sub"]}">{pct:4.1f}%</text>'
            f'<rect x="16" y="7" width="176" height="3" rx="1.5" fill="{c["track"]}"/>'
            f'<rect x="16" y="7" width="{max(4.0, 176 * (lbytes / total_bytes)):.1f}" height="3" rx="1.5" fill="{color}" opacity="0.85"/>'
            f"</g>"
        )

    # Right panel: Tactical Loadout rows
    loadout = [
        ("AGENTS", c["amber"], ["DeepSeek Harness", "Cordis", "Multi-Agent Swarm"]),
        ("SYSTEMS", c["rust"], ["Rust 2024", "Win32 / ETW", "Python", "Kotlin"]),
        ("UI / 3D", c["cyan"], ["Flet HUD", "Three.js", "WebGL", "Compose"]),
        ("VISION", c["magenta"], ["YOLO11-seg", "CLIP", "Sony .ARW", "LibRaw"]),
    ]
    loadout_svg = []
    for r_idx, (cat, cat_col, items) in enumerate(loadout):
        ry = 78 + r_idx * 34
        loadout_svg.append(
            f'<text x="514" y="{ry + 14}" font-family="{FONT_MONO}" font-size="10.5" '
            f'font-weight="700" letter-spacing="1.2" fill="{cat_col}">{esc(cat)}</text>'
        )
        ix = 592
        for item in items:
            iw = max(56, int(len(item) * 6.8 + 18))
            loadout_svg.append(
                f'<g transform="translate({ix}, {ry})">'
                f'<rect width="{iw}" height="22" rx="4.5" fill="{c["bg_pill"]}" stroke="{c["border"]}" stroke-width="0.9"/>'
                f'<text x="{iw/2:.1f}" y="14.5" text-anchor="middle" font-family="{FONT_MONO}" '
                f'font-size="10.2" fill="{c["text"]}">{esc(item)}</text>'
                f"</g>"
            )
            ix += iw + 7

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Language Telemetry and Tactical Loadout">
  <defs>
    <clipPath id="barClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6"/>
    </clipPath>
  </defs>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="{c['bg_card']}" stroke="{c['border']}" stroke-width="1"/>
  {corner_crosshairs(w, h, c['cross'], pad=15, arm=5)}

  <!-- Center Divider -->
  <line x1="482" y1="22" x2="482" y2="{h - 22}" stroke="{c['border']}" stroke-width="1" stroke-dasharray="3 4"/>

  <!-- Left Panel: Language Telemetry -->
  <polygon points="38,34 41.5,37.5 38,41 34.5,37.5" fill="{c['cyan']}"/>
  <text x="49" y="41" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="1.8" fill="{c['text']}">LANGUAGE TELEMETRY</text>
  <text x="450" y="41" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="1" fill="{c['text_muted']}">PUBLIC ORIGINAL REPOS</text>
  <line x1="34" y1="53" x2="450" y2="53" stroke="{c['border']}" stroke-width="0.9"/>

  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6" fill="{c['track']}"/>
  <g clip-path="url(#barClip)">
    {"".join(segments)}
  </g>
  {"".join(legend_svg)}

  <!-- Right Panel: Tactical Loadout -->
  <polygon points="518,34 521.5,37.5 518,41 514.5,37.5" fill="{c['amber']}"/>
  <text x="529" y="41" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="1.8" fill="{c['text']}">TACTICAL LOADOUT</text>
  <text x="926" y="41" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="1" fill="{c['text_muted']}">SYNC · {esc(stamp)}</text>
  <line x1="514" y1="53" x2="926" y2="53" stroke="{c['border']}" stroke-width="0.9"/>

  {"".join(loadout_svg)}
</svg>
"""


def render_footer(theme_name: str) -> str:
    c = THEMES[theme_name]
    w, h = 960, 56
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Tactical HUD Footer">
  <defs>
    <linearGradient id="footLine" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{c['cyan']}" stop-opacity="0"/>
      <stop offset="25%" stop-color="{c['cyan']}" stop-opacity="0.8"/>
      <stop offset="50%" stop-color="{c['amber']}" stop-opacity="0.9"/>
      <stop offset="75%" stop-color="{c['magenta']}" stop-opacity="0.8"/>
      <stop offset="100%" stop-color="{c['magenta']}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{c['bg']}" stroke="{c['border']}" stroke-width="1"/>
  <rect x="60" y="1" width="840" height="2" fill="url(#footLine)"/>
  <path d="M13,28 H23 M18,23 V33 M937,28 H947 M942,23 V33" stroke="{c['cross']}" stroke-width="1" stroke-linecap="square"/>

  <!-- Mini Perro-Ear icon on left -->
  <g transform="translate(46, 29)">
    <path d="M-8,-1 L-11,-11 L-3,-5 Z" fill="{c['amber']}"/>
    <path d="M8,-1 L11,-11 L3,-5 Z" fill="{c['amber']}"/>
    <polygon points="0,-7 7,0 0,7 -7,0" fill="none" stroke="{c['cyan']}" stroke-width="1.3"/>
    <circle cx="0" cy="0" r="2.2" fill="{c['magenta']}"/>
  </g>

  <text x="68" y="32" font-family="{FONT_MONO}" font-size="10.5" letter-spacing="1.6" fill="{c['text_sub']}">END OF TRANSMISSION // hZs-1 · STAY CURIOUS, KEEP SHIPPING</text>
  <text x="920" y="32" text-anchor="end" font-family="{FONT_MONO}" font-size="10" letter-spacing="1.4" fill="{c['text_muted']}">DUAL-THEME HUD · AUTO-SYNCED</text>
</svg>
"""


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    stats = fetch_live_stats()
    repo_stars: dict[str, int] = stats.get("repo_stars", {})

    generated: list[Path] = []
    for theme in ("dark", "light"):
        p_hero = ASSETS_DIR / f"hero-{theme}.svg"
        p_hero.write_text(render_hero(theme, stats), encoding="utf-8")
        generated.append(p_hero)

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
        f"Generated {len(generated)} SVG assets in {ASSETS_DIR} "
        f"(repos={stats['public_original_repos']}, stars={stats['total_stars']})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
