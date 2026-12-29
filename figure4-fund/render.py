#!/usr/bin/env python3
"""Render light and dark SVG/PNG assets for Figure 4."""

from __future__ import annotations

from pathlib import Path
import figure4 as model

try:
    from cairosvg import svg2png as _cairosvg_png
except ImportError:
    _cairosvg_png = None


def render_svg_to_png(svg: str, out_path: Path, output_width: int = 1400) -> None:
    if _cairosvg_png is not None:
        _cairosvg_png(bytestring=svg.encode(), write_to=str(out_path), output_width=output_width)
        return
    import cairo
    import gi

    gi.require_version("Rsvg", "2.0")
    from gi.repository import Rsvg

    handle = Rsvg.Handle.new_from_data(svg.encode("utf-8"))
    ok, w, h = handle.get_intrinsic_size_in_pixels()
    if not ok or w <= 0 or h <= 0:
        dim = handle.get_dimensions()
        w, h = float(dim.width), float(dim.height)
    scale = output_width / w
    out_w = int(round(output_width))
    out_h = int(round(h * scale))
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, out_w, out_h)
    ctx = cairo.Context(surface)
    viewport = Rsvg.Rectangle()
    viewport.x = 0
    viewport.y = 0
    viewport.width = out_w
    viewport.height = out_h
    handle.render_document(ctx, viewport)
    surface.write_to_png(str(out_path))


def make_figure4_svg(dark: bool) -> str:
    colors = {
        "bg": "#1c1c1d" if dark else "#ffffff",
        "title": "#e6e6e3" if dark else "#1a1a1a",
        "sub": "#a6a6a3" if dark else "#666666",
        "grid": "#343438" if dark else "#e4e4e2",
        "axis": "#8a8a88" if dark else "#777777",
        "bench": "#e8978a" if dark else "#a93226",
        "baseline": "#aaaaaa" if dark else "#7a7a7a",
        "moderate": "#6aa6dd" if dark else "#4385BE",
        "strong": "#e08a4c" if dark else "#DA702C",
    }
    w, h = 920, 520
    left, right, top, bottom = 74, 710, 88, 456
    ymax = 40000.0

    def sx(yr: float) -> float:
        return left + (yr / model.YEARS) * (right - left)

    def sy(val: float) -> float:
        return bottom - (min(val, ymax) / ymax) * (bottom - top)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        f'<rect width="{w}" height="{h}" fill="{colors["bg"]}"/>',
        f'<text x="{left}" y="34" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="21" font-weight="700" fill="{colors["title"]}">How long it takes to build a UBI-scale owner&#x27;s dividend</text>',
        f'<text x="{left}" y="58" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="13.5" fill="{colors["sub"]}">Annual transfer per U.S. person (real 2026 $): 20% fund cap, cash payouts + in-kind surplus shares</text>',
    ]
    for v in range(0, 45000, 5000):
        y = sy(v)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}" stroke="{colors["grid"]}" stroke-width="1"/>')
        lbl = f"${v // 1000}k" if v else "$0"
        parts.append(f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="12" fill="{colors["axis"]}">{lbl}</text>')
    for yr in range(0, 51, 10):
        x = sx(yr)
        parts.append(f'<text x="{x:.1f}" y="{bottom + 24}" text-anchor="middle" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="12" fill="{colors["axis"]}">{yr}</text>')
    parts.append(f'<text x="{(left + right) / 2:.1f}" y="{bottom + 48}" text-anchor="middle" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="12.5" fill="{colors["sub"]}">Years after enactment</text>')

    yb = sy(35000)
    parts.append(f'<line x1="{left}" y1="{yb:.1f}" x2="{right}" y2="{yb:.1f}" stroke="{colors["bench"]}" stroke-width="1.6" stroke-dasharray="7 5"/>')
    parts.append(f'<text x="{left + 8}" y="{yb - 7:.1f}" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="12" font-weight="600" fill="{colors["bench"]}">$35k cash-income reference</text>')

    for scen in model.SCENARIOS:
        res = model.simulate(scen)
        col = colors[scen["key"]]
        pts = ["{:.1f},{:.1f}".format(sx(0), sy(0))] + [
            "{:.1f},{:.1f}".format(sx(r["year"]), sy(r["combined_total"])) for r in res["rows"]
        ]
        parts.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.8" points="{" ".join(pts)}"/>')
        cy = res["cap_year"]
        if cy:
            cr = res["rows"][cy - 1]
            parts.append(f'<circle cx="{sx(cy):.1f}" cy="{sy(cr["combined_total"]):.1f}" r="4.5" fill="{col}" stroke="{colors["bg"]}" stroke-width="1.5"/>')
        last = res["rows"][-1]
        ly = sy(last["combined_total"])
        parts.append(f'<text x="{right + 12}" y="{ly - 2:.1f}" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="13" font-weight="700" fill="{col}">{scen["label"]}: ${last["combined_total"]:,.0f}</text>')
        parts.append(f'<text x="{right + 12}" y="{ly + 14:.1f}" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="11.5" fill="{colors["sub"]}">(${last["cash"]:,.0f} cash + ${last["grant_nav"]:,.0f} shares)</text>')

    parts.append(f'<text x="{left}" y="{h - 10}" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="11" fill="{colors["sub"]}">Dots mark the year the fund hits its 20% stake cap (yr 20 strong AI, yr 22 moderate, yr 26 baseline).</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def render_all(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for dark, suffix in ((False, "light"), (True, "dark")):
        svg = make_figure4_svg(dark)
        (out_dir / f"fund-dividend-{suffix}.svg").write_text(svg)
        render_svg_to_png(svg, out_dir / f"fund-dividend-{suffix}.png", output_width=1400)
