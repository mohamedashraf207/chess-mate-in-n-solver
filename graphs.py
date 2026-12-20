"""Make the report graphs from results/benchmark_results.csv.

Run from the project root:   python -m src.graphs
Optional arguments:          python -m src.graphs <csv_path> <output_folder>
"""
import csv
import math
import os
import statistics
import sys
import textwrap

import matplotlib

matplotlib.use("Agg")  # draw to files, no window needed
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, PathPatch
from matplotlib.path import Path
from matplotlib.ticker import FuncFormatter, FixedLocator, NullLocator
from matplotlib.transforms import IdentityTransform

CSV_PATH = "results/benchmark_results.csv"
OUT_DIR = "results/graphs"
DPI = 200
FIG_W = 7.5          # inches
MARGIN_X = 0.35      # inches, left edge of title / subtitle / legend

# Ink and chrome (light surface)
SURFACE = "#ffffff"
INK = "#191919"      # titles, row labels, values
INK2 = "#666666"     # axis text, subtitle, legend
GRID = "#e7e7e7"
AXIS = "#c2c2c2"

# One colour per solver, the same in every chart (colour follows the solver).
# Minimax is the neutral baseline (grey); the rest use validated categorical hues.
COLORS = {
    "minimax": "#8a8a8a",
    "alphabeta": "#257de0",          # blue
    "alphabeta_random": "#f47230",   # orange
    "alphabeta_checks": "#00b894",   # aqua
    "iddfs_checks": "#6a4ce2",       # violet
}
SOLVER_ORDER = ["minimax", "alphabeta", "alphabeta_random",
                "alphabeta_checks", "iddfs_checks"]

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"],
})

PX = 0.75  # 1 CSS pixel = 0.75 points


# ---------------------------------------------------------------- data

def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    data = {}
    for r in rows:
        data.setdefault((r["solver"], int(r["n"])), []).append(int(r["nodes"]))
    return rows, data


def avg(data, solver, n):
    vals = data[(solver, n)]
    return sum(vals) / len(vals)


def compact(v, _pos=None):
    """1, 10, 100, 1K, 10K, 100K, 1M"""
    if v >= 1_000_000:
        return f"{v / 1_000_000:g}M"
    if v >= 1000:
        return f"{v / 1000:g}K"
    return f"{v:g}"


# ---------------------------------------------------------------- layout helpers

def _wrap_balanced(text, width):
    """Wrap to at most `width` characters, with evenly sized lines (no lone last word)."""
    n_lines = math.ceil(len(text) / width)
    for w in range(math.ceil(len(text) / n_lines), width + 1):
        wrapped = textwrap.fill(text, w, break_on_hyphens=False)
        if wrapped.count("\n") + 1 <= n_lines:
            return wrapped
    return textwrap.fill(text, width, break_on_hyphens=False)


def _header_layout(title, subtitle, has_legend):
    title_txt = _wrap_balanced(title, 56)
    sub_txt = _wrap_balanced(subtitle, 92)
    n_title = title_txt.count("\n") + 1
    n_sub = sub_txt.count("\n") + 1
    height = 0.30 + n_title * 0.235 + 0.08 + n_sub * 0.18 + 0.14
    if has_legend:
        height += 0.30
    return title_txt, sub_txt, n_title, n_sub, height + 0.10


def _draw_header(fig, fig_h, title_txt, sub_txt, n_title, n_sub, legend_handles):
    y = 0.30
    fig.text(MARGIN_X / FIG_W, 1 - y / fig_h, title_txt, ha="left", va="top",
             fontsize=13, fontweight="bold", color=INK, linespacing=1.25)
    y += n_title * 0.235 + 0.08
    fig.text(MARGIN_X / FIG_W, 1 - y / fig_h, sub_txt, ha="left", va="top",
             fontsize=9, color=INK2, linespacing=1.3)
    y += n_sub * 0.18 + 0.14
    if legend_handles:
        fig.legend(handles=legend_handles, loc="upper left",
                   bbox_to_anchor=(MARGIN_X / FIG_W, 1 - y / fig_h),
                   frameon=False, ncol=len(legend_handles), fontsize=9,
                   labelcolor=INK2, handlelength=1.0, handleheight=1.0,
                   columnspacing=1.6, borderpad=0, borderaxespad=0,
                   handletextpad=0.5)


def _style_axes(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(AXIS)
    ax.spines["left"].set_linewidth(PX)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, labelsize=8.5, labelcolor=INK2)
    ax.minorticks_off()


def _decades(lo, hi):
    return [10 ** k for k in range(int(math.floor(math.log10(lo))),
                                   int(math.ceil(math.log10(hi))) + 1)
            if lo <= 10 ** k <= hi]


def _rounded_hbar(ax, y, height, x0, x1, color, r_css=4):
    """Horizontal bar: square at the baseline (left), 4px rounded at the data end.

    Drawn in pixel space so the corner radius is the same on a log axis.
    The figure is saved at the same DPI, so the pixels line up.
    """
    tr = ax.transData
    xa, ya = tr.transform((x0, y - height / 2))
    xb, yb_ = tr.transform((x1, y + height / 2))
    xl, xr = sorted((xa, xb))
    yb, yt = sorted((ya, yb_))
    r = min(r_css * DPI / 96, (yt - yb) / 2, max(xr - xl, 0))
    verts = [(xl, yb), (xr - r, yb), (xr, yb), (xr, yb + r), (xr, yt - r),
             (xr, yt), (xr - r, yt), (xl, yt), (xl, yb)]
    codes = [Path.MOVETO, Path.LINETO, Path.CURVE3, Path.CURVE3, Path.LINETO,
             Path.CURVE3, Path.CURVE3, Path.LINETO, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), facecolor=color, edgecolor="none",
                           transform=IdentityTransform(), zorder=3))


# ---------------------------------------------------------------- chart: grouped horizontal bars

def bar_chart(path, title, subtitle, xlabel, groups):
    """groups = [(header, [(row label, value, colour), ...]), ...]"""
    legend, seen = [], set()
    for _, bars in groups:
        for label, _, color in bars:
            if label not in seen:
                seen.add(label)
                legend.append(Patch(facecolor=color, label=label))

    # row positions (y grows downward)
    positions, y = [], 0.0
    for header, bars in groups:
        positions.append((y, [y + 1 + i for i in range(len(bars))]))
        y += 1 + len(bars) + 0.6
    last_bar_y = positions[-1][1][-1]
    y_top, y_bottom = -0.6, last_bar_y + 0.55
    pitch_in = 0.36
    axes_h = (y_bottom - y_top) * pitch_in

    title_txt, sub_txt, n_t, n_s, head_h = _header_layout(title, subtitle, True)
    bottom_in = 0.85
    fig_h = head_h + axes_h + bottom_in
    fig = plt.figure(figsize=(FIG_W, fig_h), dpi=DPI, facecolor=SURFACE)
    _draw_header(fig, fig_h, title_txt, sub_txt, n_t, n_s, legend)

    left_in, right_in = 1.45, 0.45
    ax = fig.add_axes([left_in / FIG_W, bottom_in / fig_h,
                       (FIG_W - left_in - right_in) / FIG_W, axes_h / fig_h])
    _style_axes(ax)

    max_v = max(v for _, bars in groups for _, v, _ in bars)
    x_max = 10 ** (math.log10(max_v) + 0.8)
    ax.set_xscale("log")
    ax.set_xlim(1, x_max)
    ax.set_ylim(y_bottom, y_top)
    ticks = _decades(1, x_max)
    ax.xaxis.set_major_locator(FixedLocator(ticks))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(compact))
    ax.xaxis.grid(True, color=GRID, linewidth=PX, linestyle="-")
    ax.set_xlabel(xlabel, fontsize=8.5, color=INK2, labelpad=8)

    # bar thickness: at most 24 CSS px, never filling the row
    pitch_css = pitch_in * 96
    bar_h = min(0.64, 22 / pitch_css)

    row_ys, row_labels = [], []
    for (header, bars), (head_y, bar_ys) in zip(groups, positions):
        ax.annotate(header, xy=(1, head_y), xytext=(6, 0), textcoords="offset points",
                    va="center", ha="left", fontsize=9.5, fontweight="bold", color=INK)
        for (label, value, color), by in zip(bars, bar_ys):
            _rounded_hbar(ax, by, bar_h, 1, value, color)
            ax.annotate(f"{value:,.0f}", xy=(value, by), xytext=(6, 0),
                        textcoords="offset points", va="center", ha="left",
                        fontsize=9, color=INK)
            row_ys.append(by)
            row_labels.append(label)
    ax.set_yticks(row_ys)
    ax.set_yticklabels(row_labels, fontsize=9, color=INK)

    fig.savefig(path, dpi=DPI, facecolor=SURFACE)
    plt.close(fig)


# ---------------------------------------------------------------- chart: lines

def line_chart(path, title, subtitle, xlabels, series, note):
    """series = [dict(name, color, xs, ys), ...]  (xs are 1, 2, 3 ...)"""
    title_txt, sub_txt, n_t, n_s, head_h = _header_layout(title, subtitle, False)
    axes_h, bottom_in = 3.5, 1.05
    fig_h = head_h + axes_h + bottom_in
    fig = plt.figure(figsize=(FIG_W, fig_h), dpi=DPI, facecolor=SURFACE)
    _draw_header(fig, fig_h, title_txt, sub_txt, n_t, n_s, None)

    left_in, right_in = 0.85, 0.25
    ax = fig.add_axes([left_in / FIG_W, bottom_in / fig_h,
                       (FIG_W - left_in - right_in) / FIG_W, axes_h / fig_h])
    _style_axes(ax)
    ax.spines["bottom"].set_visible(True)
    ax.spines["bottom"].set_color(AXIS)
    ax.spines["bottom"].set_linewidth(PX)

    max_v = max(v for s in series for v in s["ys"])
    ax.set_yscale("log")
    ax.set_ylim(0.6, 10 ** (math.log10(max_v) + 0.55))
    ax.set_xlim(0.75, 4.95)
    ticks = _decades(1, ax.get_ylim()[1])
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(compact))
    ax.yaxis.grid(True, color=GRID, linewidth=PX, linestyle="-")
    ax.set_xticks(range(1, len(xlabels) + 1))
    ax.set_xticklabels(xlabels, fontsize=9, color=INK2)
    ax.set_ylabel("Positions searched (average, log scale)", fontsize=8.5,
                  color=INK2, labelpad=8)

    for s in series:
        ax.plot(s["xs"], s["ys"], color=s["color"], linewidth=2 * PX,
                solid_capstyle="round", solid_joinstyle="round", zorder=3)
        # end dots (8px) with a 2px surface ring
        ax.plot(s["xs"], s["ys"], linestyle="none", marker="o", markersize=8 * PX,
                markerfacecolor=s["color"], markeredgecolor=SURFACE,
                markeredgewidth=2 * PX, zorder=4, clip_on=False)
        ax.annotate(f"{s['name']}  {s['ys'][-1]:,.0f}",
                    xy=(s["xs"][-1], s["ys"][-1]), xytext=(9, 0),
                    textcoords="offset points", va="center", ha="left",
                    fontsize=9, color=INK)

    fig.text(MARGIN_X / FIG_W, 0.22 / fig_h, _wrap_balanced(note, 100),
             ha="left", va="bottom", fontsize=8.5, color=INK2, linespacing=1.3)
    fig.savefig(path, dpi=DPI, facecolor=SURFACE)
    plt.close(fig)


# ---------------------------------------------------------------- tables for the report

def print_tables(rows, data):
    print("\nSummary (per solver and mate-in-N)")
    print(f"{'solver':18} {'n':>1} {'solved':>8} {'mean nodes':>11} "
          f"{'median':>8} {'max':>9} {'mean sec':>9}")
    for solver in SOLVER_ORDER:
        for n in (1, 2, 3):
            rs = [r for r in rows if r["solver"] == solver and int(r["n"]) == n]
            if not rs:
                continue
            nodes = [int(r["nodes"]) for r in rs]
            secs = [float(r["seconds"]) for r in rs]
            solved = sum(int(r["solved"]) for r in rs)
            print(f"{solver:18} {n:>1} {solved:>4}/{len(rs):<3} "
                  f"{statistics.mean(nodes):>11,.0f} {statistics.median(nodes):>8,.0f} "
                  f"{max(nodes):>9,} {statistics.mean(secs):>9.4f}")

    limit_hits = sum(r["status"] == "limit" for r in rows)
    print(f"\nSearches that hit the node limit: {limit_hits}")

    iddfs = [r for r in rows if r["solver"] == "iddfs_checks"]
    if iddfs:
        same = sum(r["found_n"] != "" and int(r["found_n"]) == int(r["n"]) for r in iddfs)
        shorter = sum(r["found_n"] != "" and int(r["found_n"]) < int(r["n"]) for r in iddfs)
        none = sum(r["found_n"] == "" for r in iddfs)
        print(f"Iterative deepening vs the puzzle's mate-in-N label: "
              f"same {same}, shorter mate found {shorter}, not found {none} "
              f"(out of {len(iddfs)})")


# ---------------------------------------------------------------- main

def main(csv_path=CSV_PATH, out_dir=OUT_DIR):
    rows, data = load(csv_path)
    os.makedirs(out_dir, exist_ok=True)
    n_puzzles = len(data[("alphabeta", 2)])

    # 1. Minimax vs alpha-beta (mate in 1 and 2)
    ratio = avg(data, "minimax", 2) / avg(data, "alphabeta", 2)
    bar_chart(
        os.path.join(out_dir, "01_minimax_vs_alphabeta.png"),
        f"Alpha-beta searches {ratio:.0f}x fewer positions than Minimax on mate in 2",
        f"Average positions searched per puzzle. The same {n_puzzles} puzzles "
        f"for both solvers. Log scale.",
        "Positions searched (average per puzzle, log scale)",
        [(f"Mate in {n}", [
            ("Minimax", avg(data, "minimax", n), COLORS["minimax"]),
            ("Alpha-beta", avg(data, "alphabeta", n), COLORS["alphabeta"]),
        ]) for n in (1, 2)],
    )

    # 2. Move ordering (mate in 2 and 3)
    ratio3 = avg(data, "alphabeta", 3) / avg(data, "alphabeta_checks", 3)
    bar_chart(
        os.path.join(out_dir, "02_move_ordering.png"),
        f"Trying checks first cuts alpha-beta's search {ratio3:.0f}x on mate in 3",
        f"Average positions searched per puzzle. The same {n_puzzles} puzzles "
        f"for every ordering. Log scale. Random order uses a fixed seed.",
        "Positions searched (average per puzzle, log scale)",
        [(f"Mate in {n}", [
            ("Default order", avg(data, "alphabeta", n), COLORS["alphabeta"]),
            ("Random order", avg(data, "alphabeta_random", n), COLORS["alphabeta_random"]),
            ("Checks first", avg(data, "alphabeta_checks", n), COLORS["alphabeta_checks"]),
        ]) for n in (2, 3)],
    )

    # 3. Growth with mate depth
    def pts(solver):
        ns = [n for n in (1, 2, 3) if (solver, n) in data]
        return ns, [avg(data, solver, n) for n in ns]

    series = []
    for solver, name in [("minimax", "Minimax"),
                         ("alphabeta", "Alpha-beta"),
                         ("alphabeta_checks", "Alpha-beta + checks first"),
                         ("iddfs_checks", "Iterative deepening + checks first")]:
        xs, ys = pts(solver)
        series.append(dict(name=name, color=COLORS[solver], xs=xs, ys=ys))
    note = "Minimax was not run on mate in 3: too slow in Python."
    if avg(data, "alphabeta_checks", 1) == avg(data, "iddfs_checks", 1):
        note += (" On mate in 1 the two checks-first lines average the same, "
                 "so their dots overlap.")
    line_chart(
        os.path.join(out_dir, "03_growth_with_depth.png"),
        "Work grows steeply with mate depth, and checks-first keeps it low",
        f"Average positions searched per puzzle, log scale. {n_puzzles} different "
        f"puzzles at each depth. Iterative deepening is not told n: it tries "
        f"mate in 1, 2, 3 in turn.",
        ["Mate in 1", "Mate in 2", "Mate in 3"],
        series,
        note,
    )

    print_tables(rows, data)
    print(f"\nGraphs saved in {out_dir}/")


if __name__ == "__main__":
    args = sys.argv[1:]
    main(*args[:2])