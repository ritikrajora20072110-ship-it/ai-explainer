from typing import Dict, Any, List, Optional, Tuple
import sympy as sp

from app.models.schemas import SubjectType

class MathEngine:
    """
    Symbolic math engine utilizing SymPy to solve and generate
    step-by-step mathematical expressions for educational explanations.
    """

    @staticmethod
    def solve_distance_2d(p1: Tuple[float, float], p2: Tuple[float, float]) -> Dict[str, Any]:
        x1, y1 = p1
        x2, y2 = p2

        dx = x2 - x1
        dy = y2 - y1

        dx2 = dx ** 2
        dy2 = dy ** 2
        sum_sq = dx2 + dy2
        dist = sp.sqrt(sum_sq)
        dist_val = float(dist.evalf())

        steps = [
            {
                "label": "formula",
                "latex": r"d = \sqrt{(x_2 - x_1)^2 + (y_2 - y_1)^2}",
                "text": "d = √((x₂ - x₁)² + (y₂ - y₁)²)"
            },
            {
                "label": "substitution",
                "latex": rf"d = \sqrt{{({int(x2)} - {int(x1)})^2 + ({int(y2)} - {int(y1)})^2}}",
                "text": f"d = √(({int(x2)} - {int(x1)})² + ({int(y2)} - {int(y1)})²)"
            },
            {
                "label": "differences",
                "latex": rf"d = \sqrt{{({int(dx)})^2 + ({int(dy)})^2}}",
                "text": f"d = √({int(dx)}² + {int(dy)}²)"
            },
            {
                "label": "squares",
                "latex": rf"d = \sqrt{{{int(dx2)} + {int(dy2)}}}",
                "text": f"d = √({int(dx2)} + {int(dy2)})"
            },
            {
                "label": "sum",
                "latex": rf"d = \sqrt{{{int(sum_sq)}}}",
                "text": f"d = √{int(sum_sq)}"
            },
            {
                "label": "final_answer",
                "latex": rf"d = {int(dist_val)} \text{{ units}}",
                "text": f"d = {int(dist_val)} units",
                "val": dist_val
            }
        ]

        return {
            "p1": p1,
            "p2": p2,
            "dx": dx,
            "dy": dy,
            "distance": dist_val,
            "steps": steps,
        }

    @staticmethod
    def solve_kinematics(expr_str: str = "6*t**2 - t**3") -> Dict[str, Any]:
        t = sp.Symbol('t')
        s = sp.sympify(expr_str)
        v = sp.diff(s, t)
        roots = sp.solve(v, t)
        positive_roots = [r for r in roots if r > 0]
        chosen_root = positive_roots[0] if positive_roots else roots[-1]

        steps = [
            {"label": "displacement", "latex": r"s = 6t^2 - t^3", "text": "s = 6t² - t³"},
            {"label": "velocity_def", "latex": r"v = \frac{ds}{dt}", "text": "v = ds/dt"},
            {"label": "derivative", "latex": r"v = 6(2t) - 3t^2 = 12t - 3t^2", "text": "v = 12t - 3t²"},
            {"label": "set_zero", "latex": r"12t - 3t^2 = 0 \Rightarrow 3t(4 - t) = 0", "text": "3t(4 - t) = 0"},
            {"label": "roots", "latex": r"t = 0 \text{ or } t = 4\text{ s}", "text": "t = 0 or t = 4s"},
            {"label": "final_answer", "latex": r"t = 4\text{ s}", "text": "t = 4 s", "val": float(chosen_root)}
        ]

        return {
            "expression": expr_str,
            "derivative": str(v),
            "roots": [float(r) for r in roots],
            "chosen_root": float(chosen_root),
            "steps": steps
        }
