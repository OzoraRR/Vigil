"""Offline, static SVG charts for the aggregate report. No image decoding."""

from html import escape
from math import log1p


def text(x, y, value, anchor="start", color="#183239"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}">{escape(str(value))}</text>'


def show(title, height, parts):
    from IPython.display import SVG, display

    display(
        SVG(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 {height}" width="860" style="max-width:100%;height:auto" role="img" font-family="sans-serif" font-size="13"><title>{escape(title)}</title><rect width="100%" height="100%" fill="white"/>{text(15, 23, title)}{"".join(parts)}</svg>'
        )
    )


def bars(values, title):
    peak = max(values.values()) or 1
    parts = []
    for i, (name, v) in enumerate(values.items()):
        y = 50 + i * 24
        parts.extend(
            [
                text(238, y, name, "end"),
                f'<rect x="248" y="{y - 12}" width="{480 * v / peak}" height="14" fill="#087f82"/>',
                text(835, y, f"{v:,.5g}" if isinstance(v, float) else f"{v:,}", "end"),
            ]
        )
    show(title, y + 18, parts)


def matrix(labels, rows, counts=False):
    peak = log1p(max(map(max, rows))) or 1
    parts = []
    for i, label in enumerate(labels):
        y = 82 + 36 * i
        parts.extend(
            [text(170, y, label, "end"), text(219 + i * 82, 50, i + 1, "middle")]
        )
        for j, v in enumerate(rows[i]):
            x = 180 + j * 82
            level = log1p(v) / peak if counts else abs(v)
            color = "#ad4220" if v < 0 else "#096770"
            parts.extend(
                [
                    f'<rect x="{x}" y="{y - 21}" width="80" height="34" fill="{color}" opacity="{level}"/>',
                    text(
                        x + 40,
                        y,
                        f"{v:,}" if counts else f"{v:.2f}",
                        "middle",
                        "white" if level > 0.63 else "#102825",
                    ),
                ]
            )
    for i, label in enumerate(labels):
        parts.append(text(18 + i % 4 * 210, y + 38 + i // 4 * 22, f"{i + 1}  {label}"))
    show(
        "Test · actual rows / predicted columns · log count scale"
        if counts
        else "Training · correlation · column key below",
        y + 82,
        parts,
    )


def lines(series, title, xlabel, ylabel, guide=None):
    colors = ["#087f82", "#af441c", "#414794"]
    xmax = max([max(xs) for xs, _ in series.values()] + [guide or 1])
    parts = [text(15, 51, ylabel), text(820, 295, xlabel, "end")]

    def x(v):
        return 80 + 720 * v / xmax

    def y(v):
        return 250 - 184 * v

    for i in range(6):
        t = i / 5
        parts.extend(
            [
                f'<path d="M80 {y(t)} H800" stroke="#ccd9dc"/>',
                text(70, y(t) + 4, f"{t:.1f}", "end"),
                text(x(t * xmax), 270, f"{t * xmax:.3g}", "middle"),
            ]
        )
    if guide:
        parts.append(
            f'<path d="M{x(guide)} 66 V250" stroke="#45545b" stroke-dasharray="4 3"/>'
        )
    for (name, (xs, ys)), color in zip(series.items(), colors):
        points = " ".join(f"{x(a)},{y(b)}" for a, b in zip(xs, ys, strict=True))
        parts.append(
            f'<polyline points="{points}" stroke="{color}" fill="none" stroke-width="2.5"/>'
        )
        if name:
            parts.append(text(300 + colors.index(color) * 135, 51, name, color=color))
    show(title, 309, parts)
