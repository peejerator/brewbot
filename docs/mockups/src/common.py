# SPDX-License-Identifier: AGPL-3.0-or-later
"""Page scaffolding and inline-SVG charts shared by the mockup directions."""

import re

from data import *  # noqa: F401,F403
from data import esc, RATE_PTS, HIST, RATE_ALL

MOCK_CSS = """
.mk { position:sticky; top:0; z-index:50; display:flex; flex-wrap:wrap; align-items:center; gap:6px 14px; padding:6px 14px;
  font:12px/1.4 system-ui, sans-serif; background:#2b2b2b; color:#f2f2f2; letter-spacing:0; text-transform:none; }
.mk b { color:#fff; } .mk a { color:#9cc7ff; text-decoration:underline; } .mk a.on { color:#fff; font-weight:700; text-decoration:none; }
.mk .sp { flex:1; } .mk button { font:inherit; color:#f2f2f2; background:#3d3d3d; border:1px solid #5a5a5a; border-radius:4px; padding:1px 8px; cursor:pointer; }
.mk button[aria-pressed=true] { background:#f2f2f2; color:#1a1a1a; }
"""

MOCK_JS = """
document.querySelectorAll('.mk button').forEach(b => b.addEventListener('click', () => {
  const t = b.dataset.t; if (t === 'auto') document.documentElement.removeAttribute('data-theme'); else document.documentElement.dataset.theme = t;
  document.querySelectorAll('.mk button').forEach(x => x.setAttribute('aria-pressed', x === b));
}));
"""


def themed(light: str, dark: str) -> str:
    """Light by default, dark by prefers-color-scheme, and either forced by the mockup's theme buttons."""
    return (
        f":root {{ color-scheme:light; {light} }}\n"
        f"@media (prefers-color-scheme: dark) {{ :root:not([data-theme=light]) {{ color-scheme:dark; {dark} }} }}\n"
        f":root[data-theme=dark] {{ color-scheme:dark; {dark} }}\n"
    )


def _lum(hex6: str) -> float:
    def ch(v: int) -> float:
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (int(hex6[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def on_colour(fill: str) -> str:
    """The first of white, near-black and black that reads at 4.5:1 or more on the solid fill."""
    for fg in ("#ffffff", "#111111", "#000000"):
        hi, lo = sorted((_lum(fg), _lum(fill)), reverse=True)
        if (hi + 0.05) / (lo + 0.05) >= 4.5:
            return fg
    raise ValueError(f"no text colour reads at 4.5:1 on {fill}")


def with_on(theme: str, names: tuple[str, ...]) -> str:
    """Append --on-<name> to a theme string for each named fill variable (6-digit hex), for glyphs drawn on that fill."""
    vals = dict(re.findall(r"--([\w-]+):(#[0-9a-fA-F]{6})\b", theme))
    return theme + "".join(f" --on-{n}:{on_colour(vals[n])};" for n in names)


def themed_on(names: tuple[str, ...], light: str, dark: str) -> str:
    """themed(), with --on-<name> text colours for the named fills in each theme."""
    return themed(with_on(light, names), with_on(dark, names))


def banner(rnd: str, label: str, pages: list[tuple[str, str]], current: str) -> str:
    links = " ".join(f'<a href="{f}"{" class=on" if f == current else ""}>{esc(n)}</a>' for n, f in pages)
    return (
        f'<div class="mk" role="note"><span>Mockup · {esc(rnd)} · <b>{esc(label)}</b> · synthetic data</span><span>{links}</span>'
        '<span class="sp"></span><span>theme <button data-t="auto" aria-pressed="true">auto</button> '
        '<button data-t="light" aria-pressed="false">light</button> <button data-t="dark" aria-pressed="false">dark</button></span>'
        '<a href="./">all mockups</a></div>'
    )


def doc(title: str, css: str, body: str) -> str:
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{esc(title)}</title><style>{MOCK_CSS}{css}</style></head><body>{body}"
        f"<script>{MOCK_JS}</script></body></html>\n"
    )


# ---------------------------------------------------------------- charts


def nice_ticks(lo, hi, n=4):
    import math

    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next((m * mag for m in (1, 2, 2.5, 5, 10) if (hi - lo) / (m * mag) <= n), 10 * mag)
    out, v = [], math.floor(lo / step) * step
    while v <= math.ceil(hi / step) * step + step / 2:
        out.append(round(v, 10))
        v += step
    return out


def fmt(v):
    return f"{v:g}"


def rate_chart(w=640, h=170, area=True, step=False, label_mean=True):
    """Games per second per 5 s bucket, with the run's mean as a dashed reference line."""
    L, Rr, T, B = 34, 10, 10, 24
    xs = [p[0] for p in RATE_PTS]
    yt = nice_ticks(0, max(p[1] for p in RATE_PTS) * 1.1, 3)
    y1 = yt[-1]

    def sx(x):
        return L + (x - 0) / (xs[-1]) * (w - L - Rr)

    def sy(y):
        return h - B - y / y1 * (h - T - B)

    g = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="games per second over time">']
    for v in yt:
        g.append(
            f'<line class="c-grid" x1="{L}" x2="{w - Rr}" y1="{sy(v):.1f}" y2="{sy(v):.1f}"/>'
            f'<text class="c-t" x="{L - 6}" y="{sy(v) + 4:.1f}" text-anchor="end">{fmt(v)}</text>'
        )
    stp = next(v for v in (30, 60, 120, 300, 600, 1200) if xs[-1] / v <= max(2, w // 110))
    for x in range(0, int(xs[-1]) + 1, stp):
        lab = f"{x // 60} min" if stp >= 60 else f"{x} s"
        g.append(f'<text class="c-t" x="{sx(x):.1f}" y="{h - 6}" text-anchor="middle">{lab}</text>')
    pts = [(0, 0)] + RATE_PTS
    if step:
        path = f"M{sx(0):.1f},{sy(0):.1f}"
        for (x0, _), (x1, y) in zip(pts, pts[1:]):
            path += f" L{sx(x0):.1f},{sy(y):.1f} L{sx(x1):.1f},{sy(y):.1f}"
    else:
        path = "M" + " L".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in pts)
    if area:
        g.append(f'<path class="c-area" d="{path} L{sx(xs[-1]):.1f},{sy(0):.1f} Z"/>')
    g.append(f'<path class="c-line" d="{path}" fill="none"/>')
    m = sy(RATE_ALL)
    g.append(f'<line class="c-ref" x1="{L}" x2="{w - Rr}" y1="{m:.1f}" y2="{m:.1f}"/>')
    if label_mean:
        g.append(f'<text class="c-t c-reft" x="{w - Rr}" y="{m - 5:.1f}" text-anchor="end">mean {RATE_ALL:.2f}</text>')
    g.append("</svg>")
    return "".join(g)


def hist_chart(w=640, h=170):
    """Finished games by length, A wins stacked under B wins."""
    L, Rr, T, B = 28, 6, 8, 24
    ymax = max(a + b for _, a, b in HIST)
    yt = nice_ticks(0, ymax, 3)
    y1 = yt[-1]
    n = len(HIST)
    bw = (w - L - Rr) / n

    def sy(y):
        return h - B - y / y1 * (h - T - B)

    g = [
        f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="finished games by number of turns, by winner">'
    ]
    for v in yt:
        g.append(
            f'<line class="c-grid" x1="{L}" x2="{w - Rr}" y1="{sy(v):.1f}" y2="{sy(v):.1f}"/>'
            f'<text class="c-t" x="{L - 6}" y="{sy(v) + 4:.1f}" text-anchor="end">{fmt(v)}</text>'
        )
    for i, (lo, a, b) in enumerate(HIST):
        x = L + i * bw + 1.5
        bwi = bw - 3
        if a:
            g.append(
                f'<rect class="c-a" x="{x:.1f}" y="{sy(a):.1f}" width="{bwi:.1f}" height="{sy(0) - sy(a):.1f}" rx="1.5">'
                f"<title>{lo}–{lo + 1} turns: {a} A wins</title></rect>"
            )
        if b:
            g.append(
                f'<rect class="c-b" x="{x:.1f}" y="{sy(a + b):.1f}" width="{bwi:.1f}" height="{sy(a) - sy(a + b) - 1:.1f}" rx="1.5">'
                f"<title>{lo}–{lo + 1} turns: {b} B wins</title></rect>"
            )
        if lo % 6 == 4:
            g.append(f'<text class="c-t" x="{x + bwi / 2:.1f}" y="{h - 6}" text-anchor="middle">{lo}</text>')
    g.append(f'<text class="c-t" x="{w - Rr}" y="{h - 6}" text-anchor="end">turns</text></svg>')
    return "".join(g)


def spark(series, w=150, h=34, cls=("c-sa", "c-sb")):
    """Two life-total lines for a running game."""
    n = max(2, len(series))

    def sx(i):
        return 2 + i / (n - 1) * (w - 4)

    def sy(v):
        return 2 + (1 - v / 20) * (h - 4)

    out = [f'<svg class="spark" viewBox="0 0 {w} {h}" aria-hidden="true" preserveAspectRatio="none">']
    for k in (0, 1):
        pts = [(0, 20)] + [(i + 1, s[k]) for i, s in enumerate(series)]
        n2 = len(pts)

        def sxx(i):
            return 2 + i / (n2 - 1) * (w - 4)

        out.append(
            f'<polyline class="{cls[k]}" fill="none" points="'
            + " ".join(f"{sxx(i):.1f},{sy(v):.1f}" for i, v in pts)
            + '"/>'
        )
    out.append("</svg>")
    return "".join(out)


def ring(parts, size=120, stroke=14, cls="ring"):
    """Donut of (class, value, title) segments starting at 12 o'clock."""
    import math

    r = (size - stroke) / 2
    c = 2 * math.pi * r
    tot = sum(v for _, v, _ in parts) or 1
    out = [
        f'<svg class="{cls}" viewBox="0 0 {size} {size}" aria-hidden="true"><g transform="rotate(-90 {size / 2} {size / 2})">'
    ]
    off = 0
    for k, v, t in parts:
        if not v:
            continue
        ln = v / tot * c
        gap = 1.5 if len([p for p in parts if p[1]]) > 1 else 0
        out.append(
            f'<circle class="{k}" cx="{size / 2}" cy="{size / 2}" r="{r:.2f}" fill="none" stroke-width="{stroke}" '
            f'stroke-dasharray="{max(0.1, ln - gap):.2f} {c:.2f}" stroke-dashoffset="{-off:.2f}"><title>{esc(t)}</title></circle>'
        )
        off += ln
    out.append("</g></svg>")
    return "".join(out)
