"""Read the fully parenthesized fragment of AnTT used for the transition."""
import ast
from pathlib import Path


def load():
    source = Path(__file__).with_name("specs").joinpath("Lib.antt").read_text()
    definitions = {}
    operators = {"+": ast.Add, "-": ast.Sub, "*": ast.Mult, "%": ast.Mod, "/": ast.FloorDiv}

    def parse():
        token = next(tokens)
        if token.isdecimal():
            return ast.Constant(int(token))
        if token in params:
            return ast.Name(token, ast.Load())
        if token != "(":
            raise ValueError(token)
        head = next(tokens)
        if head == "cond":
            result = ast.IfExp(parse(), parse(), parse())
        elif head == "leb":
            result = ast.Compare(parse(), [ast.LtE()], [parse()])
        elif head in definitions:
            args = [parse() for _ in definitions[head][0]]
            result = ast.Call(ast.Name(head, ast.Load()), args, [])
        else:
            tokens.push(head)
            left, op, right = parse(), next(tokens), parse()
            if op == "&&":
                result = ast.BoolOp(ast.And(), [left, right])
            else:
                result = ast.BinOp(left, operators[op](), right)
        if next(tokens) != ")":
            raise ValueError(name)
        return result

    class Tokens:
        def __init__(self, expression):
            self.stack = expression.replace("(", " ( ").replace(")", " ) ").split()[::-1]
            self.push = self.stack.append

        def __next__(self):
            return self.stack.pop()

    for block in source.split("\n\n"):
        if not block.startswith("abbrev pub "):
            continue
        signature, equation = block.split("\n", 1)
        lhs, rhs = equation.split("=")
        name, *params = lhs.split()
        if signature != "abbrev pub " + name + " : " + "ℕ → " * len(params) + "ℕ":
            raise ValueError(signature)
        tokens = Tokens(rhs)
        body = parse()
        if tokens.stack or name in definitions:
            raise ValueError(name)
        definitions[name] = params, body
    return definitions
