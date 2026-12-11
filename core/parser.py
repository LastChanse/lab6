from dataclasses import dataclass
from .membership import Term


@dataclass
class VarSpec:
    name: str
    value: float          # входное число (0 для выходных)
    terms: dict           # имя терма -> Term


def load_vars(path):
    specs = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if not parts:
                continue
            name, value = parts[0], float(parts[1])
            terms = {}
            i = 2
            while i < len(parts):
                tname = parts[i]
                a, b, c = map(float, parts[i + 1:i + 4])
                terms[tname] = Term(tname, a, b, c)
                i += 4
            specs[name] = VarSpec(name, value, terms)
    return specs


def load_rules(path):
    rules = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            left, right = line.split("=>")
            lv, lt = left.split()
            rv, rt = right.split()
            rules.append((lv, lt, rv, rt))
    return rules