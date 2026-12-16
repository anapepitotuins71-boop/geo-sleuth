#!/usr/bin/env python3
"""Deterministic in-memory first-order mutations. Driver uses only stdlib.
python3 tools/mutation_check.py (uv supplies the test dependencies).
Only the fast geometry contract suite is scored. No edits to the checkout.
"""
import ast
import contextlib
import copy
import io
from pathlib import Path
import random
import subprocess
import sys
import unittest

SK = Path(__file__).resolve().parents[1] / "skills/orbis-terrae"
TARGETS = {
    "geo": "distance bearing dest ll2px px2ll _out_of_china _enu _drop_m",
    "pose": "project _frame",
    "sun": "sun_position _ang_diff _refraction",
    "measure": "pixel_rays ground_point pitch",
    "terrain": "_dest_np cast",
    "tiles": "grid_points to_ll to_px",
    "board": "_inside _cov_span_m _bbox_around",
}


def changes(node):
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, (ast.Add, ast.Sub)):
            yield "sign", ast.BinOp(node.left, ast.Sub() if isinstance(node.op, ast.Add) else ast.Add(), node.right)
        if isinstance(node.op, (ast.Div, ast.Mult)):
            yield "offset", ast.BinOp(node, ast.Add(), ast.Constant(1))
    if isinstance(node, ast.Compare):
        flip = {ast.Lt:ast.LtE, ast.LtE:ast.Lt, ast.Gt:ast.GtE, ast.GtE:ast.Gt}
        for i,op in enumerate(node.ops):
            if type(op) in flip:
                new = copy.deepcopy(node)
                new.ops[i] = flip[type(op)]()
                yield "boundary", new
    if isinstance(node, ast.Call) and len(node.args)>=2:
        if ast.unparse(node.func).split(".")[-1] in ("atan2","arctan2","px2ll","ll2px","_dest_np"):
            new = copy.deepcopy(node)
            new.args[-2:] = reversed(new.args[-2:])
            yield "args", new
    if isinstance(node,ast.Subscript) and ast.unparse(node.value) in ("p","o","a","b","at"):
        if ast.unparse(node.slice) in ("0","1"):
            new = copy.deepcopy(node)
            new.slice = ast.Constant(1-int(ast.unparse(node.slice)))
            yield "axis", new


def mutants(module):
    tree = ast.parse(Path(module.__file__).read_text())
    for fn in ast.walk(tree):
        if not isinstance(fn,ast.FunctionDef) or fn.name not in TARGETS[module.__name__].split():
            continue
        nodes = list(ast.walk(fn))
        for i,node in enumerate(nodes):
            for kind,new in changes(node):
                alt = copy.deepcopy(fn)
                target = list(ast.walk(alt))[i]
                class Replace(ast.NodeTransformer):
                    def visit(self, n):
                        return new if n is target else super().visit(n)
                Replace().visit(alt)
                desc = f"{fn.name}:{node.lineno}:{node.col_offset} {kind} {ast.unparse(node)} -> {ast.unparse(new)}"
                yield desc, alt


def main():
    sys.path[:0] = [str(SK/"tests"),str(SK/"scripts")]
    import test_audit

    def run():
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            suite = unittest.defaultTestLoader.loadTestsFromModule(test_audit)
            return unittest.TextTestRunner(stream=io.StringIO(),failfast=True).run(suite)

    if not run().wasSuccessful():
        sys.exit("Baseline failed. No score.")
    total = killed = 0
    for name in TARGETS:
        mod = __import__(name)
        sample = list(mutants(mod))
        random.Random(11).shuffle(sample)
        hits = 0
        for desc,fn in sample[:16]:
            owner = {"pitch":getattr(mod,"Cam",None),"to_px":getattr(mod,"Mosaic",None),
                     "to_ll":getattr(mod,"Mosaic",None)}.get(fn.name,mod)
            old = vars(owner)[fn.name]
            scope = {}
            code = compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),mod.__file__,"exec")
            exec(code,vars(mod),scope)
            try:
                setattr(owner,fn.name,scope[fn.name])
                result = run()
            finally:
                setattr(owner,fn.name,old)
            dead = not result.wasSuccessful()
            hits += dead
            test = (result.errors+result.failures)[0][0].id() if dead else "-"
            print("KILL" if dead else "LIVE", name, desc, test)
        n = len(sample[:16])
        print(name,hits,n,flush=True)
        killed += hits
        total += n
    print("TOTAL",killed,total,f"{killed/total:.2%}")
    return int(total<60 or killed/total<.9)


if __name__ == "__main__":
    if "--worker" in sys.argv:
        sys.exit(main())
    sys.exit(subprocess.call(["uv","run","--with","numpy,pillow,geographiclib==2.1,astral==3.2",
                              "python",__file__,"--worker"]))

