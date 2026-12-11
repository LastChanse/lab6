from dataclasses import dataclass, field


@dataclass
class Rule:
    in_var: str
    in_term: str
    out_var: str
    out_term: str
    weight: float = 0.0      # w = μ(посылки)


@dataclass
class InferenceResult:
    fuzzified: dict                  # var -> {term: mu}
    rules: list                      # list[Rule] с заполненным weight
    output_vars: dict                # var -> VarSpec (только выходные)
    x_min: float
    x_max: float


def run_inference(specs, rules_raw):
    fuzzified = {}
    rules = []
    out_vars = {}
    for lv, lt, rv, rt in rules_raw:
        specs[lv].terms[lt]  # проверка существования
        specs[rv].terms[rt]
        out_vars[rv] = specs[rv]
        w = specs[lv].terms[lt].mu(specs[lv].value)
        fuzzified.setdefault(lv, {})[lt] = w
        rules.append(Rule(lv, lt, rv, rt, w))

    all_x = []
    for spec in specs.values():
        for t in spec.terms.values():
            all_x += [t.a, t.b, t.c]
    return InferenceResult(fuzzified, rules, out_vars, min(all_x), max(all_x))