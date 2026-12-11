from dataclasses import dataclass


@dataclass(frozen=True)
class Term:
    name: str
    a: float      # начало (μ=0)
    b: float      # середина (μ=1)
    c: float      # конец (μ=0)

    def mu(self, x):
        if x <= self.a or x >= self.c:
            return 0.0
        if self.a == self.b:          # вертикальный фронт
            left = 1.0
        else:
            left = (x - self.a) / (self.b - self.a)
        if self.b == self.c:          # вертикальный спад
            right = 1.0
        else:
            right = (self.c - x) / (self.c - self.b)
        return max(0.0, min(left, right, 1.0))

    @property
    def is_triangle(self):
        return self.a < self.b < self.c and (self.b - self.a) == (self.c - self.b)


def mu(term, x):
    return term.mu(x)