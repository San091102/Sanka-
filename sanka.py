#!/usr/bin/env python3
"""Sanka language interpreter.

A simple interpreter for the Sanka programming language which mixes C++ and
Python style syntax. The interpreter works by translating Sanka source into
Python code and executing it using ``exec``.

Supported features:
- print statements: ``print < expr``
- variable declarations: ``let x = 10``
- conditionals: ``if (cond):``, ``elif (cond):``, ``else:``
- loops: ``loop (i = 0; i < 10; i++):``
- functions: ``func name(a, b):`` with ``return``
- switch-case: ``switch (expr): case value: ... default: ...``

This is a minimal interpreter for demonstration purposes.
"""

import re
import sys
from typing import List


def translate_line(stripped: str) -> str:
    if not stripped:
        return ""  # blank line
    if stripped.startswith("#"):
        return stripped  # comment

    # print statement
    if stripped.startswith("print <"):
        expr = stripped.split("<", 1)[1].strip()
        if expr.startswith("(") and expr.endswith(")"):
            expr = repr(expr[1:-1])
        elif (expr.startswith('"') and expr.endswith('"')) or (
            expr.startswith("'") and expr.endswith("'")
        ):
            expr = repr(
                expr[1:-1].replace("/(", "(").replace("/)", ")")
            )
        elif re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", expr):
            expr = repr(expr)
        return f"print({expr})"

    # let variable assignment
    if stripped.startswith("let "):
        return stripped[4:]

    # if/elif with parentheses
    if stripped.startswith("if ") and stripped.endswith(":"):
        condition = stripped[3:-1].strip()
        if condition.startswith("(") and condition.endswith(")"):
            condition = condition[1:-1].strip()
        return f"if {condition}:"
    if stripped.startswith("elif ") and stripped.endswith(":"):
        condition = stripped[5:-1].strip()
        if condition.startswith("(") and condition.endswith(")"):
            condition = condition[1:-1].strip()
        return f"elif {condition}:"
    if stripped == "else:":
        return stripped

    # loop (for-style)
    if stripped.startswith("loop (") and stripped.endswith("):"):
        inside = stripped[6:-2]
        init, cond, incr = [part.strip() for part in inside.split(";")]
        m = re.match(r"([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)", init)
        if not m:
            raise SyntaxError("Invalid loop init")
        var, start = m.group(1), m.group(2)
        m = re.match(rf"{var}\s*<\s*(.+)", cond)
        if not m:
            raise SyntaxError("Only < loops are supported")
        end = m.group(1)
        step = "1"
        if incr.endswith("++"):
            step = "1"
        elif incr.endswith("--"):
            step = "-1"
        else:
            m = re.match(rf"{var}\s*\+=\s*(.+)", incr)
            if m:
                step = m.group(1)
            else:
                m = re.match(rf"{var}\s*-=?=\s*(.+)", incr)
                if m:
                    step = f"-{m.group(1)}"
        return f"for {var} in range({start}, {end}, {step}):"

    # function definitions
    if stripped.startswith("func ") and stripped.endswith(":"):
        header = stripped[5:-1]
        return f"def {header}:"

    # switch-case handled separately (needs context)
    if stripped.startswith("switch (") and stripped.endswith("):"):
        expr = stripped[8:-2].strip()
        translate_line.in_switch = True
        translate_line.first_case = True
        return f"_switch_value = {expr}"
    if stripped.startswith("case ") and stripped.endswith(":"):
        value = stripped[5:-1].strip()
        if getattr(translate_line, "first_case", False):
            translate_line.first_case = False
            return f"if _switch_value == {value}:"
        return f"elif _switch_value == {value}:"
    if stripped.startswith("default:"):
        translate_line.in_switch = False
        return "else:"

    # increment/decrement as statements (e.g., i++, i--)
    if stripped.endswith("++") and re.match(
        r"^[A-Za-z_][A-Za-z0-9_]*\+\+$", stripped
    ):
        var = stripped[:-2]
        return f"{var} += 1"
    if stripped.endswith("--") and re.match(
        r"^[A-Za-z_][A-Za-z0-9_]*--$", stripped
    ):
        var = stripped[:-2]
        return f"{var} -= 1"

    return stripped  # fallback: emit as-is (Python code)


# initialize switch tracking attributes
translate_line.in_switch = False
translate_line.first_case = False


def translate(src: List[str]) -> str:
    py_lines: List[str] = []
    case_stack: List[int] = []
    for line in src:
        leading = re.match(r"\s*", line).group(0)
        stripped = line.strip()
        if not stripped:
            py_lines.append("")
            continue

        # manage switch-case indentation
        while case_stack and len(leading) < case_stack[-1]:
            case_stack.pop()
        if case_stack and len(leading) >= case_stack[-1]:
            leading = leading[4:] if len(leading) >= 4 else ""

        translated = translate_line(stripped)

        if stripped.startswith("case ") or stripped.startswith("default"):
            case_stack.append(len(leading) + 4)
            leading = leading[4:] if len(leading) >= 4 else ""

        py_lines.append(leading + translated)
    return "\n".join(py_lines)


def run_file(path: str) -> None:
    with open(path) as f:
        src = f.readlines()
    py_code = translate(src)
    compiled = compile(py_code, path, "exec")
    exec(compiled, {})


def main(argv: List[str]) -> int:
    if len(argv) != 2:
        print("Usage: sanka.py <source.sanka>")
        return 1
    run_file(argv[1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
