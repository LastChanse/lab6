from core.parser import load_vars, load_rules
from core.inference import run_inference
from core.defuzz import defuzzify
from core.plot import plot_all

def main(kb_path="kb.txt", vars_path="vars.txt"):
    specs = load_vars(vars_path)
    rules_raw = load_rules(kb_path)
    print("VARS:", specs)
    for n, s in specs.items():
        print(n, "value=", s.value, "terms=", list(s.terms))
    result = run_inference(specs, rules_raw)

    print("Фаззификация:")
    for var, terms in result.fuzzified.items():
        for t, w in terms.items():
            print(f"  μ({var}={t}) = {w:.3f}")

    print("\nПравила (w = μ посылки):")
    for r in result.rules:
        print(f"  {r.in_var}={r.in_term} ({r.weight:.3f}) -> "
              f"{r.out_var}={r.out_term}")

    for out_var in result.output_vars:
        v_star, den = defuzzify(result, out_var)
        print(f"\nДефаззификация {out_var}: v* = {v_star}, площадь = {den:.4f}")
        plot_all(specs, result, out_var, v_star)


if __name__ == "__main__":
    main()