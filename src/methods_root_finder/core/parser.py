"""Turn the user's text into f(x) and f'(x).

User text never reaches eval(): it is checked against a character whitelist,
then parsed by SymPy with a namespace that holds only ``x`` and a fixed set of
math functions and constants, with builtins removed.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

PARSE_ERROR_MESSAGE = "Could not read the function. Example: x**3 - 2*x - 5"

X = sp.Symbol("x", real=True)

# Every name the user may type. Anything else is rejected.
_NAMESPACE: dict[str, object] = {
    "x": X,
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "log": sp.log, "ln": sp.log, "log10": lambda v: sp.log(v, 10),
    "sqrt": sp.sqrt, "abs": sp.Abs, "Abs": sp.Abs,
    "pi": sp.pi, "e": sp.E, "E": sp.E,
}

_ALLOWED_CHARS = re.compile(r"^[0-9A-Za-z_\s.+\-*/^(),]*$")
_TRANSFORMS = standard_transformations + (convert_xor, implicit_multiplication_application)

# Scalar evaluation uses the math module so domain errors raise instead of
# silently returning NaN. sign() is the derivative of abs() and has no math twin.
_SCALAR_MODULES = [{"sign": lambda v: float((v > 0) - (v < 0))}, "math"]


class ParseError(ValueError):
    """The text is not a valid function of x.

    ``str()`` is always the PRD §5.4 message; ``hint`` says what looks wrong, for the live preview.
    """

    def __init__(self, hint: str = "") -> None:
        super().__init__(PARSE_ERROR_MESSAGE)
        self.hint = hint


# ----- friendly input ------------------------------------------------------------------
# normalize() rewrites what people naturally type (x², √x, |x|, sinx, cos(x) = x, ...)
# into plain ASCII that parse_expr understands. It only rearranges text: the whitelist
# and closed namespace in to_expr still decide what is allowed.

_SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
_SYMBOLS = {
    "×": "*", "·": "*", "∙": "*", "⋅": "*", "÷": "/", "−": "-", "–": "-", "—": "-",
    "π": "pi", "∗": "*", "（": "(", "）": ")", " ": " ",
}
# Single names, longest first, used to split glued words such as "xsinx" -> "x sin x".
_WORD_NAMES = sorted(_NAMESPACE, key=len, reverse=True)
_OPENERS = set("+-*/^(,=")


def _split_word(word: str) -> list[str] | None:
    """Split a run of letters into known names (longest match first), or None if impossible."""
    if not word:
        return []
    for name in _WORD_NAMES:
        if word.startswith(name):
            rest = _split_word(word[len(name):])
            if rest is not None:
                return [name, *rest]
    return None


def _abs_bars(text: str) -> str:
    """Turn |...| into abs(...). A bar opens after an operator or at the start, else closes."""
    out: list[str] = []
    depth = 0
    for ch in text:
        if ch != "|":
            out.append(ch)
            continue
        prev = "".join(out).rstrip()[-1:]
        if depth == 0 or prev == "" or prev in _OPENERS:
            out.append("abs(")
            depth += 1
        else:
            out.append(")")
            depth -= 1
    return "".join(out)


def _sqrt_sign(text: str) -> str:
    """√(x+1) -> sqrt(x+1); √x, √2x -> sqrt(x), sqrt(2)x (the sign binds one number or name)."""
    text = text.replace("√(", "sqrt(")
    return re.sub(r"√\s*([0-9.]+|[A-Za-z_]\w*)", r"sqrt(\1)", text)


def normalize(text: str) -> str:
    """Rewrite friendly math notation into the plain syntax the parser reads."""
    for old, new in _SYMBOLS.items():
        text = text.replace(old, new)
    # x² -> x^2, sin²x -> sin^2 x
    text = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+", lambda m: "^" + m.group().translate(_SUPERSCRIPTS) + " ", text)
    text = _sqrt_sign(text)
    text = _abs_bars(text)
    # Drop a leading "f(x) =" or "y =", then read "lhs = rhs" as lhs - (rhs).
    text = re.sub(r"^\s*(?:f\s*\(\s*x\s*\)|y)\s*=", "", text)
    if text.count("=") == 1:
        lhs, rhs = text.split("=")
        if lhs.strip() and rhs.strip():
            text = f"({lhs}) - ({rhs})"
    # Glued words: "sinx" -> "sin x", "xsin" -> "x sin". Known names are left alone.
    def split(m: re.Match[str]) -> str:
        word = m.group()
        if word in _NAMESPACE:
            return word
        parts = _split_word(word)
        return " ".join(parts) if parts else word

    text = re.sub(r"[A-Za-z]+", split, text)
    return text.strip()


def _hint(text: str) -> str:
    """A short guess at what is wrong with text that did not parse."""
    if text.count("(") > text.count(")"):
        return "Missing a closing ')'."
    if text.count(")") > text.count("("):
        return "Too many ')'."
    if "=" in text:
        return "Use at most one '=' sign."
    if "__" in text or re.search(r"[A-Za-z_]\.", text):
        return "That is not allowed in a function."
    bad = sorted({c for c in text if not _ALLOWED_CHARS.match(c)})
    if bad:
        return f"Unknown symbol: {' '.join(bad)}"
    unknown = [w for w in re.findall(r"(?<![0-9])[A-Za-z_]+", text) if w not in _NAMESPACE]
    if unknown:
        return f"Unknown name '{unknown[0]}'. Use x as the variable."
    if re.search(r"[+\-*/^]\s*$", text):
        return "The function ends with an operator."
    if re.fullmatch(r"\s*[A-Za-z]+\s*", text):
        return "A function name needs an argument, e.g. sin(x)."
    return "Check the operators, e.g. 2x or 2*x, x^2."


class UndefinedError(ArithmeticError):
    """f(x) has no real value at x (log of a negative, division by zero, ...)."""

    def __init__(self, x: float) -> None:
        super().__init__(f"f(x) is undefined at x = {x:g}")
        self.x = x


def to_expr(text: str) -> sp.Expr:
    """Parse user text into a SymPy expression in x, or raise ParseError."""
    if not text or not text.strip():
        raise ParseError()
    text = normalize(text)
    if "__" in text or not _ALLOWED_CHARS.match(text):
        raise ParseError(_hint(text))
    # A dot is only allowed inside numbers, never for attribute access.
    if re.search(r"(?<![0-9])\.(?![0-9])|[A-Za-z_]\.", text):
        raise ParseError(_hint(text))
    try:
        expr = parse_expr(
            text,
            local_dict=dict(_NAMESPACE),
            global_dict={"__builtins__": {}, **_sympy_core_names()},
            transformations=_TRANSFORMS,
        )
    except Exception as exc:  # SymPy raises many kinds of errors for bad text
        raise ParseError(_hint(text)) from exc
    if not isinstance(expr, sp.Expr) or not expr.free_symbols <= {X}:
        raise ParseError(_hint(text))
    if expr.has(sp.zoo, sp.nan):  # e.g. "1/0"
        raise ParseError("Division by zero.")
    return expr


def _sympy_core_names() -> dict[str, object]:
    # parse_expr wraps numbers as Integer/Float/Rational and needs these in scope.
    return {"Integer": sp.Integer, "Float": sp.Float, "Rational": sp.Rational, "Symbol": sp.Symbol}


def _scalar(expr: sp.Expr) -> Callable[[float], float]:
    raw = sp.lambdify(X, expr, modules=_SCALAR_MODULES)

    def evaluate(x: float) -> float:
        try:
            value = raw(x)
        except (ValueError, ZeroDivisionError) as exc:
            raise UndefinedError(x) from exc
        if isinstance(value, complex):
            if value.imag != 0:
                raise UndefinedError(x)
            value = value.real
        value = float(value)
        if math.isnan(value):
            raise UndefinedError(x)
        return value  # OverflowError propagates: the caller treats it as divergence

    return evaluate


def _vector(expr: sp.Expr) -> Callable[[np.ndarray], np.ndarray]:
    raw = sp.lambdify(X, expr, modules="numpy")

    def evaluate(xs: np.ndarray) -> np.ndarray:
        with np.errstate(all="ignore"):
            ys = np.asarray(raw(xs), dtype=complex)
        out = np.where(np.abs(ys.imag) > 1e-12, np.nan, ys.real)
        return np.broadcast_to(out, np.shape(xs)).astype(float)

    return evaluate


@dataclass(frozen=True)
class ParsedFunction:
    """f(x) and f'(x) as SymPy expressions and as numeric callables."""

    expr: sp.Expr
    dexpr: sp.Expr
    f: Callable[[float], float]
    df: Callable[[float], float]
    f_vec: Callable[[np.ndarray], np.ndarray]  # NumPy version for plotting

    @property
    def text(self) -> str:
        return sp.sstr(self.expr)

    @property
    def derivative_text(self) -> str:
        return sp.sstr(self.dexpr)

    def pretty(self) -> str:
        return sp.pretty(self.expr, use_unicode=True)

    def inline(self) -> str:
        """f(x) on one line for the live preview: x**3 - 2*x - 5 -> x³ − 2·x − 5."""
        return to_inline(sp.sstr(self.expr))


_SUPERSCRIPT = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def to_inline(text: str) -> str:
    """Readable one-line math: whole-number powers as superscripts, · for times, − for minus."""
    text = re.sub(r"\*\*\(?(-?\d+)\)?(?![\d.])", lambda m: m.group(1).translate(_SUPERSCRIPT), text)
    text = text.replace("**", "^").replace("*", "·").replace(" - ", " − ")
    return re.sub(r"sqrt\(", "√(", text)


def parse_function(text: str, derivative: str | None = None) -> ParsedFunction:
    """Parse f(x). f'(x) is derived automatically unless ``derivative`` is given."""
    expr = to_expr(text)
    dexpr = to_expr(derivative) if derivative is not None else sp.diff(expr, X)
    return ParsedFunction(expr, dexpr, _scalar(expr), _scalar(dexpr), _vector(expr))
