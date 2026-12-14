import matplotlib

matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import numpy as np
import tkinter as tk
from tkinter import ttk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from .defuzz import aggregate_curve, split_into_figures


def plot_all(specs, result, v_stars):
    root = tk.Tk()
    root.title("Нечёткий вывод (Все выходные переменные)")
    root.geometry("1200x900")

    # Главная панель вкладок
    notebook = ttk.Notebook(root)
    notebook.pack(fill=tk.BOTH, expand=True)

    for out_var, v_star in v_stars.items():
        tab = tk.Frame(notebook)
        notebook.add(tab, text=f"Выход: {out_var.upper()}")

        # --- Организация скролла ---
        canvas = tk.Canvas(tab)
        v_scrollbar = ttk.Scrollbar(tab, orient="vertical", command=canvas.yview)
        h_scrollbar = ttk.Scrollbar(tab, orient="horizontal", command=canvas.xview)

        scrollable_frame = tk.Frame(canvas)

        # Обновляем scrollregion при изменении размера содержимого
        scrollable_frame.bind(
            "<Configure>",
            lambda e, c=canvas: c.configure(scrollregion=c.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)

        # Размещение
        canvas.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        tab.grid_rowconfigure(0, weight=1)
        tab.grid_columnconfigure(0, weight=1)

        # --- Строим Figure ---
        # Делаем Figure достаточно высоким, чтобы все этапы физически поместились
        fig = _build_figure_for_var(specs, result, out_var, v_star)

        # Встраиваем в Tkinter
        canvas_widget = FigureCanvasTkAgg(fig, master=scrollable_frame)
        canvas_widget.draw()
        tk_widget = canvas_widget.get_tk_widget()
        tk_widget.pack(fill="both", expand=True)

        # Привязка колесика мыши (работает, пока курсор над виджетом)
        def _on_mousewheel(event, c=canvas):
            c.yview_scroll(int(-1 * (event.delta / 120)), "units")

        tk_widget.bind("<MouseWheel>", _on_mousewheel)
        canvas.bind("<MouseWheel>", _on_mousewheel)
        scrollable_frame.bind("<MouseWheel>", _on_mousewheel)

        # Обновление scrollregion после отрисовки виджета
        tab.after(100, lambda c=canvas: c.configure(scrollregion=c.bbox("all")))

    root.mainloop()


def _build_figure_for_var(specs, result, out_var, v_star):
    active = [r for r in result.rules if r.out_var == out_var and r.weight > 0]
    spec_out = result.output_vars[out_var]
    input_vars = [n for n in specs if n != out_var]

    n_in_terms = sum(len(specs[n].terms) for n in input_vars)
    n_out_terms = len(spec_out.terms)
    max_terms = max(n_in_terms, n_out_terms, 1)

    rows = 1 + max_terms + 2
    height_ratios = [0.3] + [1] * max_terms + [1.5, 1.5]

    # ВАЖНО: высота должна быть большой, чтобы все элементы были видны.
    # Примерно 2.5 дюйма на каждую строку графика + 3 дюйма на заголовок + 4 на нижние два.
    fig_height = 3 + max_terms * 2.5 + 4
    fig = plt.Figure(figsize=(12, fig_height), constrained_layout=True)

    gs = GridSpec(rows, 2, figure=fig, height_ratios=height_ratios, wspace=0.15, hspace=0.4)

    # Заголовки
    ax_left = fig.add_subplot(gs[0, 0])
    ax_left.axis("off")
    ax_left.set_title("Этап 1. Фаззификация входов", loc='left', fontsize=14, fontweight='bold')

    ax_right = fig.add_subplot(gs[0, 1])
    ax_right.axis("off")
    ax_right.set_title("Этап 2. Модификация НМ (Было → Стало)", loc='left', fontsize=14, fontweight='bold')

    # Этапы 1 и 2
    row_idx = 1
    for in_var in input_vars:
        spec_in = specs[in_var]
        for t_name, t in spec_in.terms.items():
            if row_idx > max_terms: break
            ax_t = fig.add_subplot(gs[row_idx, 0])
            ax_t.plot([t.a, t.b, t.c], [0, 1, 0], color="k", lw=1.5)
            ax_t.axvline(spec_in.value, color="k", ls="--", lw=1)
            mu_val = t.mu(spec_in.value)
            ax_t.text(0.5, 0.85, f"μ = {mu_val:.2f}", transform=ax_t.transAxes, ha="center", color="red")
            ax_t.set_title(f"НМ «{t_name}» ({in_var} = {spec_in.value})", fontsize=10)
            ax_t.set_ylim(-0.05, 1.05)
            ax_t.grid(alpha=0.3)
            row_idx += 1

    for i, (t_name, t) in enumerate(spec_out.terms.items()):
        if i + 1 > max_terms: break
        ax_v = fig.add_subplot(gs[i + 1, 1])
        ax_v.plot([t.a, t.b, t.c], [0, 1, 0], color="gray", ls="--", lw=1.2)

        active_rule = next((r for r in active if r.out_term == t_name), None)
        if active_rule:
            w = active_rule.weight
            ax_v.plot([t.a, t.b, t.c], [0, w, 0], color="tab:orange", lw=2)
            ax_v.fill_between([t.a, t.b, t.c], [0, w, 0], alpha=0.15, color="tab:orange")
            ax_v.text(0.5, 0.85, f"* {w:.2f} =", transform=ax_v.transAxes, ha="center", color="tab:orange", fontsize=10)

        ax_v.set_title(f"НМ «{t_name}» ({out_var})", fontsize=10)
        ax_v.set_ylim(-0.05, 1.05)
        ax_v.grid(alpha=0.3)

    # Этап 3
    ax_sup = fig.add_subplot(gs[max_terms + 1, :])
    ax_sup.set_title("Этап 3. Объединение результатов (max) и точки пересечения", fontsize=12, fontweight='bold')
    xs, ys = aggregate_curve(result, out_var)
    ax_sup.fill_between(xs, ys, alpha=0.2, color="tab:blue")
    ax_sup.plot(xs, ys, color="black", lw=2)

    def find_intersection(x1, y1, x2, y2, x3, y3, x4, y4):
        denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if denom == 0: return None
        px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / denom
        py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / denom
        if min(x1, x2) - 1e-5 <= px <= max(x1, x2) + 1e-5 and min(x3, x4) - 1e-5 <= px <= max(x3,
                                                                                              x4) + 1e-5 and 0 <= py <= 1:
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
                if p: intersections.append(p)

    if intersections:
        ix, iy = zip(*intersections)
        ax_sup.plot(ix, iy, 'ro', markersize=6, label="Точки пересечения")

    for r in active:
        ax_sup.axhline(r.weight, color="gray", ls=":", lw=1)
        ax_sup.text(xs[0], r.weight + 0.02, f"w={r.weight:.2f}", fontsize=9, color="gray")

    ax_sup.set_ylim(-0.05, 1.1)
    ax_sup.grid(alpha=0.3)
    ax_sup.legend(loc="upper right")

    # Этап 4
    ax_center = fig.add_subplot(gs[max_terms + 2, :])
    ax_center.set_title("Этап 4. Нахождение центра тяжести", fontsize=12, fontweight='bold')
    ax_center.plot(xs, ys, color="k", lw=2)
    ax_center.fill_between(xs, ys, alpha=0.15, color="tab:blue")

    for idx, (xa, ha, xb, hb) in enumerate(split_into_figures(xs, ys)):
        if ha == 0 and hb == 0: continue
        ax_center.plot([xa, xb], [ha, hb], "k-", lw=0.8, alpha=0.5)
        if max(ha, hb) > 0.05 and (xb - xa) > 10:
            ax_center.text((xa + xb) / 2, (ha + hb) / 2 + 0.05, f"F{idx + 1}", ha="center", fontsize=9)

    if v_star is not None:
        mu_star = float(np.interp(v_star, xs, ys))
        ax_center.plot([v_star, v_star], [0, mu_star], color="r", ls="--", lw=1.5, alpha=0.7)
        ax_center.plot(v_star, mu_star, "o", color="red", markersize=10, markeredgecolor="darkred", markeredgewidth=2,
                       zorder=10, label=f"v* = {v_star:.2f}")
        ax_center.annotate(f"v* = {v_star:.2f}", xy=(v_star, mu_star), xytext=(12, 10), textcoords="offset points",
                           color="red", fontsize=10, fontweight="bold")
        ax_center.legend(loc="upper right")

    ax_center.set_ylim(-0.05, 1.1)
    ax_center.grid(alpha=0.3)

    return fig