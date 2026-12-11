def aggregate_curve(result, out_var, steps=2000):
    spec = result.output_vars[out_var]
    rules = [r for r in result.rules if r.out_var == out_var and r.weight > 0]
    lo, hi = result.x_min, result.x_max
    xs = [lo + (hi - lo) * i / steps for i in range(steps + 1)]
    ys = []
    for x in xs:
        h = max((r.weight * spec.terms[r.out_term].mu(x) for r in rules), default=0.0)
        ys.append(h)
    return xs, ys


def defuzzify(result, out_var, steps=2000):
    xs, ys = aggregate_curve(result, out_var, steps)
    den = sum(ys)
    if den == 0:
        return None, 0.0
    num = sum(x * y for x, y in zip(xs, ys))
    return num / den, den


def split_into_figures(xs, ys):
    figs = []
    for x0, y0, x1, y1 in zip(xs, ys, xs[1:], ys[1:]):
        if y0 == 0 and y1 == 0:
            continue
        figs.append((x0, y0, x1, y1))
    return figs


def figure_area_center(xa, ha, xb, hb):
    w = xb - xa
    if ha == 0 and hb == 0:
        return 0.0, 0.0
    if ha == hb:                           # прямоугольник
        return ha * w, (xa + xb) / 2
    if ha == 0:                            # треугольник, вершина в xb
        return 0.5 * hb * w, xa + w / 3
    if hb == 0:                            # треугольник, вершина в xa
        return 0.5 * ha * w, xa + 2 * w / 3
    area = 0.5 * (ha + hb) * w             # трапеция
    center = xa + w * (ha + 2 * hb) / (3 * (ha + hb))
    return area, center