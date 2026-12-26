"""Render the restricted AnTT natural-number transition as C and SystemVerilog."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, "formal/rattle/control")
from export import load

OUT = Path("build/verification")
INPUT = dict(
    pc=11,
    cmd=18,
    f=12,
    active=1,
    omega=1,
    key=1,
    modifier=18,
    overflow=1,
    response=2,
    stored=18,
)
OUTPUT = dict(next_pc=11, next_f=12, next_active=1, effective=18, stop=2)
OPERATORS = {ast.Add: "+", ast.Mult: "*", ast.FloorDiv: "/", ast.Mod: "%"}


def render(node, sv):
    def sub(n):
        return render(n, sv)

    if isinstance(node, ast.Name):
        return "v_" + node.id
    if isinstance(node, ast.Constant):
        return f"32'd{node.value}" if sv else f"{node.value}u"
    if isinstance(node, ast.Compare):
        return f"({sub(node.left)} <= {sub(node.comparators[0])})"
    if isinstance(node, ast.BoolOp):
        return "(" + " && ".join(map(sub, node.values)) + ")"
    if isinstance(node, ast.IfExp):
        return f"({sub(node.test)} ? {sub(node.body)} : {sub(node.orelse)})"
    if isinstance(node, ast.Call):
        return f"spec_{node.func.id}({', '.join(map(sub, node.args))})"
    if isinstance(node, ast.BinOp):
        a, b = sub(node.left), sub(node.right)
        if isinstance(node.op, ast.Sub):
            return f"(({a} >= {b}) ? ({a} - {b}) : {sub(ast.Constant(0))})"
        return f"({a} {OPERATORS[type(node.op)]} {b})"
    raise ValueError(ast.dump(node))


def bound(node, env, defs):
    """Conservative upper bound over all branches, including inactive ones."""

    def b(x):
        return bound(x, env, defs)

    if isinstance(node, ast.Call):
        args, body = defs[node.func.id]
        n = bound(body, dict(zip(args, map(b, node.args), strict=True)), defs)
    elif isinstance(node, ast.Name):
        n = env[node.id]
    elif isinstance(node, ast.Constant):
        n = node.value
    elif isinstance(node, ast.IfExp):
        b(node.test)
        n = max(b(node.body), b(node.orelse))
    elif isinstance(node, (ast.BoolOp, ast.Compare)):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.expr):
                b(child)
        n = 1
    elif isinstance(node, ast.BinOp):
        a, c = b(node.left), b(node.right)
        if isinstance(node.op, (ast.Mod, ast.FloorDiv)) and (
            not isinstance(node.right, ast.Constant) or not c
        ):
            raise ValueError("divisor must be a positive constant")
        if isinstance(node.op, ast.Mod):
            n = min(a, c - 1)
        elif isinstance(node.op, ast.FloorDiv):
            n = a // c
        else:
            n = {ast.Sub: a, ast.Mult: a * c, ast.Add: a + c}[type(node.op)]
    else:
        raise ValueError(ast.dump(node))
    if not 0 <= n < 2**32:
        raise ValueError("unsafe natural intermediate")
    return n


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    defs = load()
    c = [
        "/* Generated from control/specs/Lib.antt */",
        "#include <limits.h>",
        "#if UINT_MAX != 4294967295U",
        "#error expected 32-bit unsigned",
        "#endif",
    ]
    sv = [
        "module control_ref("
        + ", ".join(
            f"{direction} [{w - 1}:0] {k}"
            for direction, fields in (("input", INPUT), ("output", OUTPUT))
            for k, w in fields.items()
        )
        + ");"
    ]
    for name, (params, body) in defs.items():
        fn = "spec_" + name
        sig = ", ".join("unsigned v_" + x for x in params)
        c.append(
            f"static inline unsigned {fn}({sig}) {{ return {render(body, False)}; }}"
        )
        sig = ", ".join("input [31:0] v_" + x for x in params)
        sv.append(
            f"function automatic [31:0] {fn}({sig}); {fn} = {render(body, True)}; endfunction"
        )
    c.append("struct control_result { unsigned " + ", ".join(OUTPUT) + "; };")
    c.append(
        "static inline struct control_result control_ref("
        + ", ".join("unsigned " + k for k in INPUT)
        + ") { struct control_result r;"
    )
    for field in OUTPUT:
        name = field.replace("_", "")
        params, body = defs[name]
        bound(body, {k: (1 << INPUT[k]) - 1 for k in params}, defs)
        call = f"spec_{name}({', '.join(params)})"
        sv.append(f"assign {field} = {call};")
        c.append(f"r.{field} = {call};")
    c.append("return r; }")
    sv.append("endmodule")
    for ext, lines in (("sv", sv), ("h", c)):
        (OUT / ("ref." + ext)).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    generate()
