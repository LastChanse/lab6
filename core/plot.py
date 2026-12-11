import matplotlib

matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import numpy as np

from .defuzz import aggregate_curve, split_into_figures


def plot_all(specs, result, out_var, v_star):
    fig = plt.figure(figsize=(14, 12), constrained_layout=True)

    gs = GridSpec(6, 2, figure=fig, height_ratios=[0.5, 1, 1, 1, 1.1, 1.1], wspace=0.15, hspace=0.35)

    input_var = next((n for n in specs if n != out_var), None)
    spec_in = specs[input_var] if input_var else None
    spec_out = result.output_vars[out_var]
    active = [r for r in result.rules if r.out_var == out_var and r.weight > 0]

    ax_text_left = fig.add_subplot(gs[0, 0])
    ax_text_left.axis("off")
    ax_text_left.set_title("Этап 1. Значения принадлежности для входа", loc='left', fontsize=11)
    if spec_in:
        text_lines = []
        for t_name in spec_in.terms:
            val = spec_in.terms[t_name].mu(spec_in.value)
            text_lines.append(f"m_{t_name} = {val:.2f}")
        ax_text_left.text(0.1, 0.5, "   ".join(text_lines), fontsize=11, fontfamily="monospace")

    ax_text_right = fig.add_subplot(gs[0, 1])
    ax_text_right.axis("off")
    ax_text_right.set_title("Этап 2. Модификация НМ (Было → Стало)", loc='left', fontsize=11)

    if spec_in:
        for i, (t_name, t) in enumerate(spec_in.terms.items()):
            ax_t = fig.add_subplot(gs[i + 1, 0])
            ax_t.plot([t.a, t.b, t.c], [0, 1, 0], color="k", lw=1.5)
            ax_t.axvline(spec_in.value, color="k", ls="--", lw=1)
            ax_t.set_title(f"НМ «{t_name} {input_var}»", fontsize=9)
            ax_t.set_ylim(-0.05, 1.05)
            ax_t.grid(alpha=0.3)
            ax_t.tick_params(labelsize=8)

    for i, (t_name, t) in enumerate(spec_out.terms.items()):
        ax_v = fig.add_subplot(gs[i + 1, 1])
        ax_v.plot([t.a, t.b, t.c], [0, 1, 0], color="gray", ls="--", lw=1.2)

        active_rule = next((r for r in active if r.out_term == t_name), None)
        if active_rule:
            w = active_rule.weight
            ax_v.plot([t.a, t.b, t.c], [0, w, 0], color="tab:orange", lw=2)
            ax_v.fill_between([t.a, t.b, t.c], [0, w, 0], alpha=0.15, color="tab:orange")
            ax_v.text(0.5, 0.85, f"* {w:.2f} =", transform=ax_v.transAxes, ha="center", color="tab:orange", fontsize=10)

        ax_v.set_title(f"НМ «{t_name} {out_var}»", fontsize=9)
        ax_v.set_ylim(-0.05, 1.05)
        ax_v.grid(alpha=0.3)
        ax_v.tick_params(labelsize=8)

    # ==========================================
    # ЭТАП 3: Объединение (max) и точки пересечения
    # ==========================================
    ax_sup = fig.add_subplot(gs[4, :])
    ax_sup.set_title("Этап 3. Объединение результатов (max) и точки пересечения фигур", fontsize=11)

    xs, ys = aggregate_curve(result, out_var)
    ax_sup.fill_between(xs, ys, alpha=0.2, color="tab:blue", label="Итоговая фигура (max)")
    ax_sup.plot(xs, ys, color="black", lw=2)

    def find_intersection(x1, y1, x2, y2, x3, y3, x4, y4):
        denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if denom == 0:
            return None
        px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / denom
        py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / denom
        if min(x1, x2) - 1e-5 <= px <= max(x1, x2) + 1e-5 and \
                min(x3, x4) - 1e-5 <= px <= max(x3, x4) + 1e-5 and \
                0 <= py <= 1:
            return px, py
        return None

    intersections = []
    for i, r1 in enumerate(active):
        t1 = spec_out.terms[r1.out_term]
        x1, y1 = [t1.a, t1.b, t1.c], [0, r1.weight, 0]
        ax_sup.plot(x1, y1, color="tab:orange", lw=1.2, linestyle="--")
        for j in range(i + 1, len(active)):
            r2 = active[j]
            t2 = spec_out.terms[r2.out_term]
            x2, y2 = [t2.a, t2.b, t2.c], [0, r2.weight, 0]
            for p in [
                find_intersection(x1[0], y1[0], x1[1], y1[1], x2[0], y2[0], x2[1], y2[1]),
                find_intersection(x1[1], y1[1], x1[2], y1[2], x2[1], y2[1], x2[2], y2[2]),
                find_intersection(x1[0], y1[0], x1[1], y1[1], x2[1], y2[1], x2[2], y2[2]),
                find_intersection(x1[1], y1[1], x1[2], y1[2], x2[0], y2[0], x2[1], y2[1]),
            ]:
                if p:
                    intersections.append(p)

    if intersections:
        ix, iy = zip(*intersections)
        ax_sup.plot(ix, iy, 'ro', markersize=6, label="Точки пересечения (изломы)")

    for r in active:
        ax_sup.axhline(r.weight, color="gray", ls=":", lw=1)
        ax_sup.text(xs[0], r.weight + 0.02, f"w={r.weight:.2f}", fontsize=9, color="gray")

    ax_sup.set_ylim(-0.05, 1.1)
    ax_sup.grid(alpha=0.3)
    ax_sup.legend(loc="upper right")

    # ==========================================
    # ЭТАП 4: Центр тяжести — ТОЧКА v* на фигуре
    # ==========================================
    ax_center = fig.add_subplot(gs[5, :])
    ax_center.set_title("Этап 4. Нахождение центра тяжести (дефаззификация)", fontsize=11)
    ax_center.plot(xs, ys, color="k", lw=2)
    ax_center.fill_between(xs, ys, alpha=0.15, color="tab:blue")

    for idx, (xa, ha, xb, hb) in enumerate(split_into_figures(xs, ys)):
        if ha == 0 and hb == 0:
            continue
        ax_center.plot([xa, xb], [ha, hb], "k-", lw=0.8, alpha=0.5)
        if max(ha, hb) > 0.05 and (xb - xa) > 10:
            ax_center.text((xa + xb) / 2, (ha + hb) / 2 + 0.05,
                           f"F{idx + 1}", ha="center", fontsize=9)

    if v_star is not None:
        mu_star = float(np.interp(v_star, xs, ys))
        ax_center.plot([v_star, v_star], [0, mu_star],
                       color="r", ls="--", lw=1.5, alpha=0.7)
        ax_center.plot(v_star, mu_star, "o",
                       color="red", markersize=10,
                       markeredgecolor="darkred", markeredgewidth=2,
                       zorder=10,
                       label=f"Центр тяжести v* = {v_star:.2f}")
        ax_center.annotate(f"v* = {v_star:.2f}\nμ* = {mu_star:.2f}",
                           xy=(v_star, mu_star),
                           xytext=(12, 10), textcoords="offset points",
                           color="red", fontsize=10, fontweight="bold")
        ax_center.legend(loc="upper right")

    ax_center.set_ylim(-0.05, 1.1)
    ax_center.grid(alpha=0.3)

    plt.show()