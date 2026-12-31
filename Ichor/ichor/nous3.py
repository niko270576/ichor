"""Ichor: η Νους και η Νους 2 σε μία γλώσσα, με γρήγορες συναρτήσεις σε κώδικα μηχανής.

Παίρνει από τη Rust και τη Blood ό,τι κάνει τα προγράμματα γρήγορα και σίγουρα:
- «γρήγορη συνάρτηση»: γίνεται κώδικας μηχανής (μέσω C), με ελέγχους για υπερχείλιση, όρια λίστας και διαίρεση με το μηδέν.
  Τύποι προαιρετικοί, όπως στην Python: τους βρίσκει από την πρώτη κλήση, ή τους γράφεις όπως στη Rust (ν: ακέραιος).
- «δοκιμή "όνομα":» μέσα στο πρόγραμμα, και δοκιμές με τυχαίες τιμές που μικραίνουν μόνες τους το παράδειγμα που αποτυγχάνει.
- «ταυτόχρονα:» και «ταυτόχρονα για ...»: πολλά πράγματα μαζί, και περιμένει να τελειώσουν όλα.
"""
import ast
import ctypes
import hashlib
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import nous

NousError = nous.NousError


def plain(s):
    return nous.plain(str(s)).lower()


# ==================================================================== 1. ΓΡΗΓΟΡΕΣ ΣΥΝΑΡΤΗΣΕΙΣ

SCALAR = {"ακεραιος": "i64", "int": "i64", "i64": "i64", "αριθμος": "i64",
          "δεκαδικος": "f64", "float": "f64", "f64": "f64",
          "λογικο": "bool", "bool": "bool"}
LIST_WORDS = {"λιστα", "list", "πινακας", "array"}
CTYPE = {"i64": "i64", "f64": "double", "bool": "i64"}
LIMIT = 3000 if os.name == "nt" else 10000

PRELUDE = r"""
#include <math.h>
#include <stdint.h>
typedef long long i64;
#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif
#if defined(__TINYC__)
#define _Thread_local
static inline int ovf_add(i64 a, i64 b, i64 *r) { if ((b > 0 && a > INT64_MAX - b) || (b < 0 && a < INT64_MIN - b)) return 1; *r = a + b; return 0; }
static inline int ovf_sub(i64 a, i64 b, i64 *r) { if ((b < 0 && a > INT64_MAX + b) || (b > 0 && a < INT64_MIN + b)) return 1; *r = a - b; return 0; }
static inline int ovf_mul(i64 a, i64 b, i64 *r) { if (a == 0 || b == 0) { *r = 0; return 0; }
    if ((a == -1 && b == INT64_MIN) || (b == -1 && a == INT64_MIN)) return 1;
    i64 c = (i64)((unsigned long long)a * (unsigned long long)b); if (c / b != a) return 1; *r = c; return 0; }
#define __builtin_add_overflow ovf_add
#define __builtin_sub_overflow ovf_sub
#define __builtin_mul_overflow ovf_mul
#endif
static _Thread_local int nerr = 0;
static _Thread_local i64 depth = 0;
#define ERR(c) do { if (!nerr) nerr = (c); } while (0)
static inline i64 n_add(i64 a, i64 b) { i64 r; if (__builtin_add_overflow(a, b, &r)) ERR(1); return r; }
static inline i64 n_sub(i64 a, i64 b) { i64 r; if (__builtin_sub_overflow(a, b, &r)) ERR(1); return r; }
static inline i64 n_mul(i64 a, i64 b) { i64 r; if (__builtin_mul_overflow(a, b, &r)) ERR(1); return r; }
static inline i64 n_fdiv(i64 a, i64 b) { if (b == 0) { ERR(2); return 0; } if (a == INT64_MIN && b == -1) { ERR(1); return 0; }
    i64 q = a / b; if ((a % b != 0) && ((a < 0) != (b < 0))) q--; return q; }
static inline i64 n_mod(i64 a, i64 b) { if (b == 0) { ERR(2); return 0; } if (b == -1) return 0;
    i64 m = a % b; if (m != 0 && ((m < 0) != (b < 0))) m += b; return m; }
static inline double n_div(double a, double b) { if (b == 0) { ERR(2); return 0; } return a / b; }
static inline double n_fmod(double a, double b) { if (b == 0) { ERR(2); return 0; }
    double m = fmod(a, b); if (m != 0 && ((m < 0) != (b < 0))) m += b; return m; }
static inline i64 n_pow(i64 a, i64 e) { if (e < 0) { ERR(4); return 0; } i64 r = 1;
    while (e) { if (e & 1) r = n_mul(r, a); e >>= 1; if (e) a = n_mul(a, a); } return r; }
static inline i64 n_idx(i64 i, i64 n) { if (i < 0) i += n; if (i < 0 || i >= n) { ERR(3); return 0; } return i; }
static inline double n_sqrt(double x) { if (x < 0) { ERR(5); return 0; } return sqrt(x); }
static inline double n_log(double x) { if (x <= 0) { ERR(5); return 0; } return log(x); }
static inline i64 n_abs(i64 a) { if (a == INT64_MIN) { ERR(1); return 0; } return a < 0 ? -a : a; }
static inline i64 n_imin(i64 a, i64 b) { return a < b ? a : b; }
static inline i64 n_imax(i64 a, i64 b) { return a > b ? a : b; }
static inline i64 n_int(double x) { if (!(x > -9.2e18 && x < 9.2e18)) { ERR(1); return 0; } return (i64)x; }
EXPORT int n_err(void) { int e = nerr; nerr = 0; depth = 0; return e; }
"""

ERRORS = {
    1: (OverflowError, "Ο αριθμός έγινε πολύ μεγάλος για γρήγορη συνάρτηση (πάνω από 9 πεντάκις εκατομμύρια). "
                       "Χρησιμοποίησε δεκαδικούς ή απλή συνάρτηση."),
    2: (ZeroDivisionError, "Διαίρεση με το μηδέν."),
    3: (IndexError, "Ζήτησες θέση που δεν υπάρχει στη λίστα."),
    4: (ValueError, "Αρνητική δύναμη σε ακέραιους: γράψε π.χ. 2.0 ** ν."),
    5: (ValueError, "Μαθηματικό λάθος: ρίζα ή λογάριθμος αρνητικού αριθμού."),
    6: (RecursionError, f"Η αναδρομή πήγε πολύ βαθιά: πάνω από {f'{LIMIT:,}'.replace(',', '.' if nous.LANG == 'el' else ',')} κλήσεις στη σειρά."
                        + " Ίσως η συνάρτηση καλεί τον εαυτό της χωρίς τέλος."),
    7: (AssertionError, "Ο έλεγχος «βεβαιώσου» απέτυχε μέσα σε γρήγορη συνάρτηση."),
}


class Unsupported(Exception):
    def __init__(self, why, node=None):
        super().__init__(why)
        self.why, self.line = why, getattr(node, "lineno", 0)


def type_of_value(v):
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "i64"
    if isinstance(v, float):
        return "f64"
    dt = getattr(getattr(v, "dtype", None), "kind", None)
    if dt is not None and getattr(v, "ndim", 0) == 1:
        return "arr_f64" if dt == "f" else "arr_i64" if dt in "iub" else None
    if isinstance(v, (list, tuple)):
        if all(isinstance(x, (int, bool)) and not isinstance(x, float) for x in v):
            return "arr_i64"
        if all(isinstance(x, (int, float, bool)) for x in v):
            return "arr_f64"
    return None


def annotation(node):
    if node is None:
        return None
    if isinstance(node, ast.Name) and plain(node.id) in SCALAR:
        return SCALAR[plain(node.id)]
    if isinstance(node, ast.Constant) and node.value is None:
        return "void"
    if isinstance(node, ast.Name) and plain(node.id) in LIST_WORDS:
        return None  # λίστα χωρίς είδος: το είδος βγαίνει από την πρώτη κλήση
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and plain(node.value.id) in LIST_WORDS:
        inner = annotation(node.slice)
        if inner in ("i64", "f64", "bool"):
            return "arr_" + ("f64" if inner == "f64" else "i64")
    raise Unsupported("ο τύπος «" + ast.unparse(node) + "» δεν γίνεται γρήγορος. Γράψε ακέραιος, δεκαδικός, λογικό ή π.χ. λίστα[ακέραιος]", node)


def num(t):
    return t in ("i64", "f64", "bool")


def unify(a, b):
    if a == b:
        return a
    if num(a) and num(b):
        return "f64" if "f64" in (a, b) else "i64"
    return None


class Unit:
    """Ένα αρχείο C με μια συνάρτηση και ό,τι άλλο καλεί."""

    def __init__(self):
        self.done, self.order, self.busy, self.n = {}, [], {}, 0

    def specialize(self, fast, args):
        key = (fast.key, tuple(args))
        if key in self.done:
            return self.done[key][0], self.done[key][1]
        if key in self.busy:  # κλήση στον εαυτό της: τύπος επιστροφής που υποθέτουμε προσωρινά
            return self.busy[key]
        self.n += 1
        cname = f"f{self.n}"
        guess = fast.ret or "i64"
        for _ in range(4):
            self.busy[key] = (cname, guess)
            code, ret, proto = Gen(self, fast, args, cname, guess).build()
            if ret == guess or fast.ret:
                break
            guess = ret
        del self.busy[key]
        self.done[key] = (cname, ret, code, proto)
        self.order.append(key)
        return cname, ret


class Gen:
    def __init__(self, unit, fast, args, cname, ret_guess):
        self.u, self.f, self.args, self.cname, self.ret = unit, fast, args, cname, ret_guess
        self.vars, self.names, self.found_ret = {}, {}, set()
        self.tmp = 0

    # -- ονόματα για τη C
    def cvar(self, name):
        if name not in self.names:
            self.names[name] = f"v{len(self.names)}"
        return self.names[name]

    def build(self):
        node = self.f.node
        params = [a.arg for a in node.args.args]
        if len(params) != len(self.args):
            raise Unsupported(f"η «{node.name}» θέλει {len(params)} τιμές")
        for p, t in zip(params, self.args):
            self.vars[p] = t
        for _ in range(6):  # οι τύποι των τοπικών μεταβλητών, ώσπου να μην αλλάζουν
            before = dict(self.vars)
            self.infer(node.body)
            if before == self.vars:
                break
        body = self.block(node.body, 1)
        ret = self.f.ret or (unify_all(self.found_ret) if self.found_ret else "void")
        if ret is None:
            raise Unsupported("επιστρέφει διαφορετικά είδη τιμών", node)
        self.ret = ret
        decl = []
        for p, t in zip(params, self.args):
            v = self.cvar(p)
            decl.append(f"{'double' if t == 'arr_f64' else 'i64'} *{v}_p, i64 {v}_n" if t.startswith("arr_") else f"{CTYPE[t]} {v}")
        locs = [f"    {CTYPE[t]} {self.cvar(n)} = 0;" for n, t in self.vars.items() if n not in params]
        cret = "void" if ret == "void" else CTYPE[ret]
        sig = f"{cret} {self.cname}({', '.join(decl) or 'void'})"
        inner = f"static {cret} {self.cname}_b({', '.join(decl) or 'void'})"
        call = ", ".join((f"{self.cvar(p)}_p, {self.cvar(p)}_n" if t.startswith("arr_") else self.cvar(p))
                         for p, t in zip(params, self.args))
        zero = "" if ret == "void" else " 0"
        code = (f"static {cret} {self.cname}_b({', '.join(decl) or 'void'});\n"
                f"static {sig} {{\n    if (++depth > {LIMIT}) {{ ERR(6); depth--; return{zero}; }}\n"
                + (f"    {self.cname}_b({call}); depth--;\n}}\n" if ret == "void" else
                   f"    {cret} r = {self.cname}_b({call}); depth--; return r;\n}}\n")
                + inner + " {\n" + "\n".join(locs) + ("\n" if locs else "") + body + (f"\n    return{zero};" if True else "") + "\n}\n")
        return code, ret, f"static {sig};\n"

    # -- τύποι πριν από τον κώδικα
    def infer(self, stmts):
        for s in stmts:
            if isinstance(s, ast.Assign):
                for t in s.targets:
                    self.bind(t, s.value)
            elif isinstance(s, ast.AnnAssign) and isinstance(s.target, ast.Name):
                self.vars[s.target.id] = annotation(s.annotation)
            elif isinstance(s, ast.AugAssign) and isinstance(s.target, ast.Name):
                if s.target.id in self.vars:
                    try:
                        t = self.binop_type(self.vars[s.target.id], self.etype(s.value), s.op)
                        if t:
                            self.vars[s.target.id] = unify(self.vars[s.target.id], t) or self.vars[s.target.id]
                    except Unsupported:
                        pass
            elif isinstance(s, ast.For) and isinstance(s.target, ast.Name):
                self.vars.setdefault(s.target.id, self.for_type(s))
                self.infer(s.body)
            elif isinstance(s, (ast.If, ast.While)):
                self.infer(s.body)
                self.infer(s.orelse)
            elif isinstance(s, ast.Return) and s.value is not None:
                try:
                    self.found_ret.add(self.etype(s.value))
                except Unsupported:
                    pass

    def bind(self, target, value):
        if isinstance(target, ast.Name):
            try:
                t = self.etype(value)
            except Unsupported:
                return
            if t not in ("i64", "f64", "bool"):
                return
            old = self.vars.get(target.id)
            self.vars[target.id] = t if old is None else (unify(old, t) or old)
        elif isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple) and len(target.elts) == len(value.elts):
            for a, b in zip(target.elts, value.elts):
                self.bind(a, b)

    def for_type(self, s):
        it = s.iter
        if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range":
            return "i64"
        if isinstance(it, ast.Name) and self.vars.get(it.id, "").startswith("arr_"):
            return self.vars[it.id][4:]
        raise Unsupported("το «για» γίνεται γρήγορο μόνο με range(...) ή με λίστα", s)

    def etype(self, n):
        return self.expr(n)[1]

    # -- εκφράσεις: (κώδικας C, τύπος)
    def expr(self, n):
        if isinstance(n, ast.Constant):
            v = n.value
            if isinstance(v, bool):
                return ("1" if v else "0"), "bool"
            if isinstance(v, int):
                if not -(2 ** 63) <= v < 2 ** 63:
                    raise Unsupported("αριθμός πολύ μεγάλος για γρήγορη συνάρτηση", n)
                return (f"({v}LL)" if v != -(2 ** 63) else "INT64_MIN"), "i64"
            if isinstance(v, float):
                if v != v:
                    return "NAN", "f64"
                if v in (float("inf"), float("-inf")):
                    return ("INFINITY" if v > 0 else "(-INFINITY)"), "f64"
                return repr(v) if any(c in repr(v) for c in ".e") else repr(v) + ".0", "f64"
            raise Unsupported("γρήγορες συναρτήσεις δουλεύουν μόνο με αριθμούς", n)
        if isinstance(n, ast.Name):
            if n.id in self.vars:
                t = self.vars[n.id]
                return (self.cvar(n.id), t)
            g = self.f.globals.get(n.id, None)
            if isinstance(g, (bool, int, float)):  # σταθερά του προγράμματος
                return self.expr(ast.Constant(g))
            raise Unsupported(f"δεν ξέρει το «{n.id}» (μέσα σε γρήγορη συνάρτηση μπαίνουν αριθμοί, λίστες αριθμών "
                              "και άλλες γρήγορες συναρτήσεις)", n)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "math":
            if n.attr in ("pi", "e", "tau", "inf"):
                return {"pi": "3.141592653589793", "e": "2.718281828459045", "tau": "6.283185307179586",
                        "inf": "INFINITY"}[n.attr], "f64"
        if isinstance(n, ast.BinOp):
            a, ta = self.expr(n.left)
            b, tb = self.expr(n.right)
            t = self.binop_type(ta, tb, n.op)
            return self.binop(a, ta, b, tb, n.op, n), t
        if isinstance(n, ast.UnaryOp):
            a, t = self.expr(n.operand)
            if isinstance(n.op, ast.Not):
                return f"(!({a}))", "bool"
            if isinstance(n.op, ast.UAdd):
                return a, t
            if isinstance(n.op, ast.USub):
                return (f"n_sub(0, {a})", "i64") if t in ("i64", "bool") else (f"(-({a}))", "f64")
            if isinstance(n.op, ast.Invert) and t in ("i64", "bool"):
                return f"(~({a}))", "i64"
        if isinstance(n, ast.BoolOp):
            parts = []
            for v in n.values:
                c, t = self.expr(v)
                if t != "bool":
                    raise Unsupported("τα «και» και «ή» θέλουν συγκρίσεις (π.χ. χ > 0 και χ < 10)", n)
                parts.append(f"({c})")
            return "(" + (" && " if isinstance(n.op, ast.And) else " || ").join(parts) + ")", "bool"
        if isinstance(n, ast.Compare):
            ops = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}
            out, left = [], self.expr(n.left)
            for op, right in zip(n.ops, n.comparators):
                r = self.expr(right)
                if type(op) not in ops or not (num(left[1]) and num(r[1])):
                    raise Unsupported("αυτή η σύγκριση δεν γίνεται γρήγορη", n)
                out.append(f"(({left[0]}) {ops[type(op)]} ({r[0]}))")
                left = r
            return "(" + " && ".join(out) + ")", "bool"
        if isinstance(n, ast.IfExp):
            c, tc = self.expr(n.test)
            a, ta = self.expr(n.body)
            b, tb = self.expr(n.orelse)
            t = unify(ta, tb)
            if t is None:
                raise Unsupported("οι δύο τιμές του «αν ... αλλιώς» είναι διαφορετικού είδους", n)
            return f"(({c}) ? ({self.conv(a, ta, t)}) : ({self.conv(b, tb, t)}))", t
        if isinstance(n, ast.Subscript):
            arr = n.value
            if isinstance(arr, ast.Name) and self.vars.get(arr.id, "").startswith("arr_"):
                i, ti = self.expr(n.slice)
                if ti not in ("i64", "bool"):
                    raise Unsupported("η θέση σε λίστα πρέπει να είναι ακέραιος", n)
                v = self.cvar(arr.id)
                return f"{v}_p[n_idx({i}, {v}_n)]", self.vars[arr.id][4:]
        if isinstance(n, ast.Call):
            return self.call(n)
        raise Unsupported(f"το «{ast.unparse(n)[:40]}» δεν γίνεται γρήγορο", n)

    def binop_type(self, ta, tb, op):
        if not (num(ta) and num(tb)):
            raise Unsupported("πράξη με κάτι που δεν είναι αριθμός")
        ints = ta in ("i64", "bool") and tb in ("i64", "bool")
        if isinstance(op, ast.Div):
            return "f64"
        if isinstance(op, (ast.BitAnd, ast.BitOr, ast.BitXor, ast.LShift, ast.RShift)):
            if not ints:
                raise Unsupported("πράξεις bit μόνο με ακέραιους")
            return "i64"
        return "i64" if ints else "f64"

    def binop(self, a, ta, b, tb, op, node):
        ints = ta in ("i64", "bool") and tb in ("i64", "bool")
        fa, fb = f"((double)({a}))", f"((double)({b}))"
        if isinstance(op, ast.Add):
            return f"n_add({a}, {b})" if ints else f"({fa} + {fb})"
        if isinstance(op, ast.Sub):
            return f"n_sub({a}, {b})" if ints else f"({fa} - {fb})"
        if isinstance(op, ast.Mult):
            return f"n_mul({a}, {b})" if ints else f"({fa} * {fb})"
        if isinstance(op, ast.Div):
            return f"n_div({fa}, {fb})"
        if isinstance(op, ast.FloorDiv):
            return f"n_fdiv({a}, {b})" if ints else f"floor(n_div({fa}, {fb}))"
        if isinstance(op, ast.Mod):
            return f"n_mod({a}, {b})" if ints else f"n_fmod({fa}, {fb})"
        if isinstance(op, ast.Pow):
            return f"n_pow({a}, {b})" if ints else f"pow({fa}, {fb})"
        bits = {ast.BitAnd: "&", ast.BitOr: "|", ast.BitXor: "^"}
        if type(op) in bits:
            return f"(({a}) {bits[type(op)]} ({b}))"
        if isinstance(op, (ast.LShift, ast.RShift)):
            return f"(({a}) {'<<' if isinstance(op, ast.LShift) else '>>'} ({b}))"
        raise Unsupported("αυτή η πράξη δεν γίνεται γρήγορη", node)

    def conv(self, code, t, want):
        if t == want or (want == "i64" and t == "bool") or (want == "bool" and t == "i64"):
            return code
        if want == "f64" and t in ("i64", "bool"):
            return f"((double)({code}))"
        if want in ("i64", "bool") and t == "f64":
            raise Unsupported("δεκαδικός εκεί που περιμένει ακέραιο: γράψε int(...)")
        raise Unsupported("λάθος είδος τιμής")

    def call(self, n):
        if n.keywords:
            raise Unsupported("ονομαστικά ορίσματα δεν γίνονται γρήγορα", n)
        f = n.func
        args = [self.expr(a) for a in n.args]
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "math":
            name = f.attr
            one = {"sqrt": "n_sqrt", "sin": "sin", "cos": "cos", "tan": "tan", "exp": "exp", "log": "n_log",
                   "asin": "asin", "acos": "acos", "atan": "atan", "fabs": "fabs", "log2": "log2", "log10": "log10",
                   "sinh": "sinh", "cosh": "cosh", "tanh": "tanh"}
            if name in one and len(args) == 1:
                return f"{one[name]}((double)({args[0][0]}))", "f64"
            if name in ("floor", "ceil", "trunc") and len(args) == 1:
                return f"n_int({name}((double)({args[0][0]})))", "i64"
            if name in ("atan2", "hypot", "pow", "fmod") and len(args) == 2:
                fn = "n_fmod" if name == "fmod" else name
                return f"{fn}((double)({args[0][0]}), (double)({args[1][0]}))", "f64"
            if name == "isqrt" and len(args) == 1:
                return f"n_int(floor(sqrt((double)({args[0][0]}))))", "i64"
            raise Unsupported(f"το math.{name} δεν γίνεται γρήγορο", n)
        if not isinstance(f, ast.Name):
            raise Unsupported("αυτή η κλήση δεν γίνεται γρήγορη", n)
        name = f.id
        if name == "len" and len(n.args) == 1 and isinstance(n.args[0], ast.Name) and self.vars.get(n.args[0].id, "").startswith("arr_"):
            return f"{self.cvar(n.args[0].id)}_n", "i64"
        if name == "abs" and len(args) == 1:
            return (f"n_abs({args[0][0]})", "i64") if args[0][1] in ("i64", "bool") else (f"fabs({args[0][0]})", "f64")
        if name in ("min", "max") and len(args) >= 2:
            t = args[0][1]
            for _, ti in args[1:]:
                t = unify(t, ti)
            if t is None:
                raise Unsupported(f"το {name} θέλει αριθμούς", n)
            code = self.conv(args[0][0], args[0][1], t)
            for c, ti in args[1:]:
                c = self.conv(c, ti, t)
                code = (f"n_i{name}({code}, {c})" if t == "i64" else f"f{name}({code}, {c})")
            return code, t
        if name == "int" and len(args) == 1:
            return (args[0][0], "i64") if args[0][1] in ("i64", "bool") else (f"n_int(trunc({args[0][0]}))", "i64")
        if name == "float" and len(args) == 1:
            return f"((double)({args[0][0]}))", "f64"
        if name == "bool" and len(args) == 1:
            return f"(({args[0][0]}) != 0)", "bool"
        if name == "round" and len(args) == 1:
            return (args[0][0], "i64") if args[0][1] in ("i64", "bool") else (f"n_int(rint({args[0][0]}))", "i64")
        target = FAST.get(self.f.globals.get(name)) if callable(self.f.globals.get(name)) else None
        if name == self.f.node.name and target is None:
            target = self.f
        if target is None:
            raise Unsupported(f"η «{name}» δεν είναι γρήγορη συνάρτηση (βάλε «γρήγορη» μπροστά της)", n)
        types = []
        for (c, t), a in zip(args, n.args):
            types.append(t)
        cname, ret = self.u.specialize(target, types)
        parts = []
        for (c, t), a in zip(args, n.args):
            if t.startswith("arr_"):
                v = self.cvar(a.id) if isinstance(a, ast.Name) else None
                if v is None:
                    raise Unsupported("λίστα σε κλήση μπαίνει μόνο με το όνομά της", n)
                parts.append(f"{v}_p, {v}_n")
            else:
                parts.append(c)
        if ret == "void":
            return f"{cname}({', '.join(parts)})", "void"
        return f"{cname}({', '.join(parts)})", ret

    # -- εντολές
    def block(self, stmts, d):
        return "\n".join(self.stmt(s, d) for s in stmts)

    def stmt(self, s, d):
        p = "    " * d
        if isinstance(s, ast.Pass):
            return p + ";"
        if isinstance(s, ast.Expr):
            if isinstance(s.value, ast.Constant) and isinstance(s.value.value, str):
                return p + ";"  # περιγραφή της συνάρτησης
            c, _ = self.expr(s.value)
            return p + c + ";"
        if isinstance(s, ast.Return):
            if s.value is None:
                return p + "return" + ("" if self.ret == "void" else " 0") + ";"
            c, t = self.expr(s.value)
            self.found_ret.add(t)
            want = self.f.ret or self.ret
            if self.f.ret and num(t) and num(want):
                return p + f"return {self.conv(c, t, want)};"
            if want != "void" and num(t) and num(want) and unify(t, want) == want:
                return p + f"return {self.conv(c, t, want)};"
            return p + f"return {c};"
        if isinstance(s, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            return self.assign(s, p)
        if isinstance(s, ast.If):
            c, _ = self.expr(s.test)
            out = p + f"if ({c}) {{\n" + self.block(s.body, d + 1) + "\n" + p + "}"
            if s.orelse:
                out += " else {\n" + self.block(s.orelse, d + 1) + "\n" + p + "}"
            return out
        if isinstance(s, ast.While):
            if s.orelse:
                raise Unsupported("«όσο ... αλλιώς» δεν γίνεται γρήγορο", s)
            c, _ = self.expr(s.test)
            return p + f"while (({c}) && !nerr) {{\n" + self.block(s.body, d + 1) + "\n" + p + "}"
        if isinstance(s, ast.For):
            return self.loop(s, p, d)
        if isinstance(s, ast.Break):
            return p + "break;"
        if isinstance(s, ast.Continue):
            return p + "continue;"
        if isinstance(s, ast.Assert):
            c, _ = self.expr(s.test)
            return p + f"if (!({c})) ERR(7);"
        raise Unsupported(f"η εντολή «{ast.unparse(s).splitlines()[0][:40]}» δεν γίνεται γρήγορη", s)

    def store(self, target, code, t, p):
        if isinstance(target, ast.Name):
            want = self.vars.get(target.id)
            if want is None or want.startswith("arr_"):
                raise Unsupported(f"το «{target.id}» δεν αλλάζει μέσα σε γρήγορη συνάρτηση", target)
            return p + f"{self.cvar(target.id)} = {self.conv(code, t, want)};"
        if isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) \
                and self.vars.get(target.value.id, "").startswith("arr_"):
            i, ti = self.expr(target.slice)
            v = self.cvar(target.value.id)
            self.f.writes.add(target.value.id)
            return p + f"{v}_p[n_idx({i}, {v}_n)] = {self.conv(code, t, self.vars[target.value.id][4:])};"
        raise Unsupported("αυτή η ανάθεση δεν γίνεται γρήγορη", target)

    def assign(self, s, p):
        if isinstance(s, ast.AnnAssign):
            if s.value is None:
                return p + ";"
            c, t = self.expr(s.value)
            return self.store(s.target, c, t, p)
        if isinstance(s, ast.AugAssign):
            cur, tc = self.expr(s.target)
            v, tv = self.expr(s.value)
            t = self.binop_type(tc, tv, s.op)
            return self.store(s.target, self.binop(cur, tc, v, tv, s.op, s), t, p)
        if len(s.targets) == 1 and isinstance(s.targets[0], ast.Tuple) and isinstance(s.value, ast.Tuple):
            tg, vals = s.targets[0].elts, s.value.elts
            if len(tg) != len(vals):
                raise Unsupported("διαφορετικό πλήθος τιμών", s)
            out = []
            temps = []
            for v in vals:  # πρώτα υπολογίζονται όλες οι τιμές, όπως στην Python (α, β = β, α + β)
                c, t = self.expr(v)
                self.tmp += 1
                name = f"t{self.tmp}"
                out.append(p + f"{CTYPE.get(t, 'double')} {name} = {c};")
                temps.append((name, t))
            for target, (name, t) in zip(tg, temps):
                out.append(self.store(target, name, t, p))
            return p + "{\n" + "\n".join("    " + x for x in out) + "\n" + p + "}"
        c, t = self.expr(s.value)
        return "\n".join(self.store(target, c, t, p) for target in s.targets)

    def loop(self, s, p, d):
        if s.orelse:
            raise Unsupported("«για ... αλλιώς» δεν γίνεται γρήγορο", s)
        if not isinstance(s.target, ast.Name):
            raise Unsupported("στο «για» βάλε ένα όνομα", s)
        v = self.cvar(s.target.id)
        it = s.iter
        body = self.block(s.body, d + 1)
        self.tmp += 1
        k = self.tmp
        if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range":
            a = [self.expr(x) for x in it.args]
            if any(t not in ("i64", "bool") for _, t in a) or not 1 <= len(a) <= 3:
                raise Unsupported("το range θέλει ακέραιους", s)
            start, stop, step = ("0", a[0][0], "1") if len(a) == 1 else (a[0][0], a[1][0], a[2][0] if len(a) == 3 else "1")
            return (p + f"{{ i64 s{k} = {start}, e{k} = {stop}, d{k} = {step};\n"
                    + p + f"  if (d{k} == 0) ERR(5);\n"
                    + p + f"  for (i64 i{k} = s{k}; !nerr && (d{k} > 0 ? i{k} < e{k} : i{k} > e{k}); i{k} += d{k}) {{\n"
                    + p + f"    {v} = i{k};\n" + body + "\n" + p + "  }\n" + p + "}")
        arr = self.cvar(it.id)
        return (p + f"for (i64 i{k} = 0; !nerr && i{k} < {arr}_n; i{k}++) {{\n" + p + f"    {v} = {arr}_p[i{k}];\n"
                + body + "\n" + p + "}")


def unify_all(ts):
    t = None
    for x in ts:
        if x == "void":
            continue
        t = x if t is None else unify(t, x)
        if t is None:
            return None
    return t or "void"


# ---- ο compiler της C στον υπολογιστή σου
_cc, _cc_lock, _said = [], threading.Lock(), set()


def find_cc():
    if _cc:
        return _cc[0]
    found = None
    env = os.environ.get("NOUS_CC")
    if env:
        found = None if env.strip().lower() == "none" else env.split()
    elif sys.platform != "emscripten":
        for c in ("cc", "clang", "gcc", "tcc"):
            if shutil.which(c):
                found = [shutil.which(c)]
                break
        if not found:
            try:
                import ziglang  # noqa: F401  ο zig φέρνει έτοιμο compiler C για Windows, Mac και Linux
                found = [sys.executable, "-m", "ziglang", "cc"]
            except ImportError:
                pass
    _cc.append(found)
    return found


def cache_dir():
    base = os.environ.get("LOCALAPPDATA") if os.name == "nt" else os.environ.get("XDG_CACHE_HOME")
    d = Path(base or Path.home() / ".cache") / "nous3"
    d.mkdir(parents=True, exist_ok=True)
    return d


def native(source):
    """Κάνει τη C κώδικα μηχανής και τον φυλάει, ώστε την επόμενη φορά να είναι έτοιμος αμέσως."""
    cc = find_cc()
    if not cc:
        return None
    ext = ".dll" if os.name == "nt" else ".dylib" if sys.platform == "darwin" else ".so"
    key = hashlib.sha256((source + " ".join(cc) + sys.platform).encode()).hexdigest()[:24]
    with nous.trusted():
        d = cache_dir()
        lib = d / f"n{key}{ext}"
        if not lib.exists():
            with _cc_lock:
                if not lib.exists():
                    tmp = Path(tempfile.mkdtemp(prefix="nous3-"))
                    src = tmp / "f.c"
                    src.write_text(source, "utf-8")
                    out = tmp / ("f" + ext)
                    cmd = [*cc, "-O3", "-shared", "-o", str(out), str(src)]
                    if os.name != "nt":
                        cmd[len(cc):len(cc)] = ["-fPIC"]
                        cmd.append("-lm")
                    try:
                        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
                    except OSError as e:
                        shutil.rmtree(tmp, ignore_errors=True)
                        raise Unsupported(f"δεν ξεκινάει ο compiler C ({e.strerror or e})") from None
                    if r.returncode != 0 or not out.exists():
                        shutil.rmtree(tmp, ignore_errors=True)
                        raise Unsupported("ο compiler C δεν το δέχτηκε: " + (r.stderr.strip().splitlines() or ["?"])[0][:160])
                    shutil.move(str(out), str(lib))
                    shutil.rmtree(tmp, ignore_errors=True)
        return ctypes.CDLL(str(lib))


FAST = {}   # η απλή συνάρτηση της Python -> η γρήγορη


class Fast:
    """Μια «γρήγορη συνάρτηση». Γίνεται κώδικας μηχανής στην πρώτη κλήση, για τα είδη τιμών που της δίνεις."""

    def __init__(self, func, source, line):
        tree = ast.parse(source)
        self.node = tree.body[0]
        self.node.decorator_list = []
        self.py, self.line, self.globals = func, line, func.__globals__
        self.key = id(self)
        self.name = self.node.name
        self.writes = set()
        self.compiled, self.failed = {}, None
        a = self.node.args
        if a.vararg or a.kwarg or a.kwonlyargs or a.defaults or a.posonlyargs:
            self.failed = "θέλει απλά ονόματα στις τιμές της, χωρίς προεπιλογές ή *"
        try:
            self.fixed = [annotation(x.annotation) if x.annotation is not None else None for x in a.args]
            self.ret = annotation(self.node.returns) if self.node.returns is not None else None
        except Unsupported as e:
            self.fixed, self.ret, self.failed = [None] * len(a.args), None, e.why
        FAST[func] = self

    def slow(self, why):
        if why and self.name not in _said:
            _said.add(self.name)
            print(f"(Η «{self.name}» τρέχει σαν απλή συνάρτηση: {why}.)")

    def entry(self, types):
        if types in self.compiled:
            return self.compiled[types]
        unit = Unit()
        cname, ret = unit.specialize(self, list(types))
        params = []
        for i, t in enumerate(types):
            params.append(f"{'double' if t == 'arr_f64' else 'i64'} *a{i}p, i64 a{i}n" if t.startswith("arr_") else f"{CTYPE[t]} a{i}")
        args = ", ".join(f"a{i}p, a{i}n" if t.startswith("arr_") else f"a{i}" for i, t in enumerate(types))
        cret = "void" if ret == "void" else CTYPE[ret]
        protos = "".join(unit.done[k][3] for k in unit.order)
        src = PRELUDE + protos + "".join(unit.done[k][2] for k in unit.order) + \
            f"EXPORT {cret} nous_entry({', '.join(params) or 'void'}) {{ " + \
            ("" if ret == "void" else "return ") + f"{cname}({args}); }}\n"
        lib = native(src)
        if lib is None:
            self.compiled[types] = None
            return None
        fn = lib.nous_entry
        cargs = []
        for t in types:
            if t.startswith("arr_"):
                cargs += [ctypes.POINTER(ctypes.c_double if t == "arr_f64" else ctypes.c_longlong), ctypes.c_longlong]
            else:
                cargs.append(ctypes.c_double if t == "f64" else ctypes.c_longlong)
        fn.argtypes = cargs
        fn.restype = None if ret == "void" else ctypes.c_double if ret == "f64" else ctypes.c_longlong
        lib.n_err.restype = ctypes.c_int
        self.compiled[types] = (fn, ret, lib.n_err)
        return self.compiled[types]

    def __call__(self, *args):
        if self.failed:
            self.slow(self.failed)
            return self.py(*args)
        if len(args) != len(self.fixed):
            return self.py(*args)
        types = []
        for v, want in zip(args, self.fixed):
            t = type_of_value(v)
            if t is None:
                self.slow(f"πήρε «{type(v).__name__}», ενώ γρήγορα γίνονται μόνο αριθμοί και λίστες αριθμών")
                return self.py(*args)
            if want and want != t:
                if (want, t) in (("f64", "i64"), ("f64", "bool"), ("i64", "bool"), ("bool", "i64"), ("arr_f64", "arr_i64")):
                    t = want
                else:
                    raise NousError(f"Η «{self.name}» περιμένει {self.say_type(want)} και πήρε {self.say_type(t)}.")
            types.append(t)
        types = tuple(types)
        try:
            e = self.entry(types)
        except Unsupported as x:
            self.failed = x.why
            self.slow(x.why)
            return self.py(*args)
        if e is None:
            self.slow_no_cc()
            return self.py(*args)
        fn, ret, err = e
        cargs, keep, back = [], [], []
        for v, t in zip(args, types):
            if t.startswith("arr_"):
                ct = ctypes.c_double if t == "arr_f64" else ctypes.c_longlong
                if hasattr(v, "ctypes") and getattr(v, "flags", None) is not None and v.flags["C_CONTIGUOUS"] \
                        and v.dtype.itemsize == 8 and v.dtype.kind == ("f" if t == "arr_f64" else "i"):
                    cargs += [v.ctypes.data_as(ctypes.POINTER(ct)), len(v)]
                else:
                    buf = (ct * len(v))(*v)
                    keep.append(buf)
                    cargs += [buf, len(v)]
                    if isinstance(v, list):
                        back.append((v, buf, t))
                    elif hasattr(v, "dtype"):
                        back.append((v, buf, t))
            else:
                cargs.append(float(v) if t == "f64" else int(v))
        r = fn(*cargs)
        code = err()
        for v, buf, t in back:  # οι αλλαγές στη λίστα φαίνονται και έξω, όπως στην Python
            v[:] = list(buf) if isinstance(v, list) else buf[:]
        if code:
            kind, msg = ERRORS.get(code, (RuntimeError, "Λάθος στη γρήγορη συνάρτηση."))
            e = kind(msg)
            e.nous_msg = True  # το μήνυμα είναι ήδη γραμμένο για τον άνθρωπο
            raise e
        if ret == "void":
            return None
        return bool(r) if ret == "bool" else r

    @staticmethod
    def say_type(t):
        return {"i64": "ακέραιο", "f64": "δεκαδικό", "bool": "λογικό", "arr_i64": "λίστα ακεραίων",
                "arr_f64": "λίστα δεκαδικών"}.get(t, t)

    def slow_no_cc(self):
        if "cc" in _said:
            return
        _said.add("cc")
        if sys.platform == "emscripten":
            print("(Στον browser οι γρήγορες συναρτήσεις τρέχουν σαν απλές. Για την πλήρη ταχύτητα άνοιξε τον Κόμβο "
                     "σαν πρόγραμμα.)")
        else:
            print("(Οι γρήγορες συναρτήσεις τρέχουν σαν απλές, γιατί δεν βρέθηκε compiler C. Για 5 ως 40 φορές "
                     "ταχύτητα γράψε μία φορά: εγκατάσταση(\"γρήγορη\").)")


def fast(source, line=0):
    def wrap(func):
        f = Fast(func, source, line)

        def call(*a):
            return f(*a)
        call.__name__, call.__doc__, call.__wrapped__ = func.__name__, func.__doc__, func
        FAST[call] = f
        return call
    return wrap


# ==================================================================== 2. ΔΟΚΙΜΕΣ

class Tape:
    """Τυχαίες τιμές για μια δοκιμή. Θυμάται τι έδωσε, ώστε να μικρύνει το παράδειγμα που αποτυγχάνει."""

    def __init__(self, seed=0, replay=None):
        self.rng, self.replay, self.log = random.Random(seed), replay, []

    def _raw(self, n):
        n = max(1, int(n))
        if self.replay is not None:
            v = self.replay[len(self.log)] if len(self.log) < len(self.replay) else 0
            v = min(max(0, v), n - 1)
        else:
            v = self.rng.randrange(n)
        self.log.append(v)
        return v

    def pick(self, n):
        """Ακέραιος από 0 ως n-1."""
        return self._raw(n)

    def between(self, a, b):
        """Ακέραιος από a ως b."""
        return a + self._raw(b - a + 1)

    def real(self):
        """Δεκαδικός από 0 ως 1."""
        return self._raw(1_000_001) / 1_000_000

    def coin(self):
        return bool(self._raw(2))

    def choice(self, items):
        items = list(items)
        return items[self._raw(len(items))]

    def numbers(self, size=10, top=100):
        """Λίστα με έως size ακέραιους από 0 ως top-1."""
        return [self._raw(top) for _ in range(self._raw(size + 1))]

    def text(self, size=10):
        abc = "αβγδεζηθικλμνξοπρστυφχψω abcdefghijklmnopqrstuvwxyz"
        return "".join(abc[self._raw(len(abc))] for _ in range(self._raw(size + 1)))

    # ελληνικά ονόματα
    αριθμός = αριθμος = pick
    ανάμεσα = αναμεσα = between
    δεκαδικός = δεκαδικος = real
    κορώνα = κορωνα = coin
    διάλεξε = διαλεξε = choice
    αριθμοί = αριθμοι = numbers
    κείμενο = κειμενο = text


TESTS = []


def add_test(name, func, line, prop=False):
    TESTS.append((str(name), func, line, prop))


def where(e, filename):
    for f in reversed(traceback.extract_tb(e.__traceback__)):
        if f.filename == filename:
            return f.lineno
    return 0


def failing(func, values, kind):
    try:
        func(Tape(replay=values))
    except Exception as e:  # noqa: BLE001
        return type(e) is kind
    return False


def shrink(func, values, kind):
    """Μικραίνει τις τυχαίες τιμές όσο η δοκιμή εξακολουθεί να αποτυγχάνει, όπως η Blood και η Hypothesis."""
    best, tries = list(values), 0
    changed = True
    while changed and tries < 400:
        changed = False
        for i in range(len(best)):
            for cand in (0, best[i] // 2, best[i] - 1):
                if tries >= 400 or cand < 0 or cand >= best[i]:
                    continue
                trial = best[:i] + [cand] + best[i + 1:]
                tries += 1
                if failing(func, trial, kind):
                    best, changed = trial, True
                    break
        for i in range(len(best) - 1, -1, -1):  # και με λιγότερες τιμές
            trial = best[:i] + best[i + 1:]
            tries += 1
            if tries < 400 and failing(func, trial, kind):
                best, changed = trial, True
    return best


def run_tests(filename, runs=100):
    if not TESTS:
        return
    ok, bad = 0, 0
    for name, func, line, prop in TESTS:
        try:
            if prop:
                for seed in range(runs):
                    tape = Tape(seed)
                    try:
                        func(tape)
                    except Exception as e:  # noqa: BLE001
                        small = shrink(func, tape.log, type(e))
                        t = Tape(replay=small)
                        try:
                            func(t)
                        except Exception as e2:  # noqa: BLE001
                            e = e2
                        raise Failed(e, f"με τυχαία σειρά {seed}, μικρότερο παράδειγμα: {t.log}") from None
            else:
                func()
            ok += 1
        except Failed as f:
            bad += 1
            report(name, f.error, filename, line, f.note)
        except Exception as e:  # noqa: BLE001
            bad += 1
            report(name, e, filename, line, "")
    passed = f"{ok} πέρασε" if ok == 1 else f"{ok} πέρασαν"
    failed = f", {bad} απέτυχε" if bad == 1 else f", {bad} απέτυχαν" if bad else " ✓"
    print(f"\nΔοκιμές: {passed}{failed}")
    TESTS.clear()


class Failed(Exception):
    def __init__(self, error, note):
        super().__init__(str(error))
        self.error, self.note = error, note


def report(name, e, filename, line, note):
    msg, at = nous.explain(e, filename)
    if isinstance(e, AssertionError) and not str(e):
        msg = "Ο έλεγχος «βεβαιώσου» δεν ισχύει."
    print(f"✗ Δοκιμή «{name}» (γραμμή {at or line}): {msg}" + (f"\n  {note}" if note else ""))


# ==================================================================== 3. ΤΑΥΤΟΧΡΟΝΑ

def together(funcs):
    """Τρέχει όλα μαζί και περιμένει να τελειώσουν. Αν ένα αποτύχει, το λάθος του φαίνεται."""
    if not funcs:
        return []
    with ThreadPoolExecutor(max_workers=min(32, len(funcs))) as pool:
        futures = [pool.submit(f) for f in funcs]
        out, first = [], None
        for fu in futures:
            try:
                out.append(fu.result())
            except BaseException as e:  # noqa: BLE001
                out.append(None)
                first = first or e
    if first:
        raise first
    return out


def each_together(items, body):
    items = list(items)
    if not items:
        return
    workers = min(64, max(4, (os.cpu_count() or 4) * 2), len(items))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for fu in [pool.submit(body, x) for x in items]:
            fu.result()


def install_fast():
    """Βάζει τον zig: έναν compiler C που κατεβαίνει με το pip, για Windows, Mac και Linux (περίπου 50 MB)."""
    if find_cc() and "ziglang" not in " ".join(find_cc()):
        print(f"Υπάρχει ήδη compiler C ({Path(find_cc()[0]).name}). Οι γρήγορες συναρτήσεις τρέχουν σε κώδικα μηχανής.")
        return True
    print("$ pip install ziglang")
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "ziglang"]
    with nous.trusted():
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        if r.returncode and "externally-managed" in (r.stdout + r.stderr):
            r = subprocess.run(cmd + ["--user", "--break-system-packages"], capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise NousError("Δεν μπήκε ο zig: " + (r.stderr.strip().splitlines() or ["?"])[-1][:200])
    _cc.clear()
    _said.discard("cc")
    import importlib
    importlib.invalidate_caches()
    print("Έτοιμο: οι γρήγορες συναρτήσεις τρέχουν πια σε κώδικα μηχανής. Ξανάτρεξε το πρόγραμμά σου.")
    return True


# ==================================================================== 4. ΚΩΔΙΚΑΣ RUST ΚΑΙ BLOOD ΜΕΣΑ ΣΤΟ ΠΡΟΓΡΑΜΜΑ
#
#   rust:
#       pub fn fib(n: i64) -> i64 { if n < 2 { n } else { fib(n - 1) + fib(n - 2) } }
#   blood:
#       pub fn average(xs: [f64]) -> f64 { ... }
#
# Ο compiler της Νους κρατάει τον κώδικα όπως είναι και κάνει τις «pub fn» ονόματα του προγράμματος. Στην εκτέλεση
# ο κώδικας περνάει από τον αληθινό compiler της Rust (rustc) ή της Blood, γίνεται βιβλιοθήκη και φυλάγεται.

NATIVE_HEAD = re.compile(r"^([ \t]*)(rust|blood)[ \t]*:[ \t]*(#.*)?$", re.I)
PUB_FN = re.compile(r"^pub[ \t]+fn[ \t]+([^\W\d]\w*)", re.M)
NATIVE_NAME = {"rust": "Rust", "blood": "Blood"}


def extract_native(source, v3):
    """Βγάζει τα μπλοκ rust: / blood: πριν από τη μετάφραση. Κάθε μπλοκ γίνεται μία γραμμή Python στην ίδια θέση,
    και οι υπόλοιπες γραμμές του μένουν κενές, ώστε οι αριθμοί γραμμών να μένουν ίδιοι."""
    lines = source.split("\n")
    i = 0
    while i < len(lines):
        m = NATIVE_HEAD.match(lines[i])
        if not m:
            i += 1
            continue
        pad, lang = m[1], m[2].lower()
        j, body = i + 1, []
        while j < len(lines) and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) > len(pad)):
            body.append(lines[j])
            j += 1
        while body and not body[-1].strip():
            body.pop()
            j -= 1
        if not body:
            i += 1
            continue
        if not v3:
            raise nous.NousError(f"Ο κώδικας {NATIVE_NAME[lang]} μπαίνει στην Ichor: γράψε «ιχώρ» στην πρώτη γραμμή.", i + 1)
        cut = min(len(b) - len(b.lstrip()) for b in body if b.strip())
        code = "\n".join(b[cut:] for b in body)
        names = PUB_FN.findall(code)
        target = (", ".join(names) + ("," if len(names) == 1 else "") + " = ") if names else ""
        lines[i] = f"{pad}{target}_n.native({lang!r}, {code!r}, {i + 1}, {tuple(names)!r})"
        for k in range(i + 1, j):
            lines[k] = ""
        i = j
    return "\n".join(lines)


_tools, _native_lock = {}, threading.Lock()


def find_tool(lang):
    """Πού είναι ο rustc ή ο blood: NOUS_RUSTC / NOUS_BLOOD, μετά το PATH, μετά ο φάκελος που βάζει ο εγκαταστάτης."""
    if lang in _tools:
        return _tools[lang]
    name = "rustc" if lang == "rust" else "blood"
    exe = ".exe" if os.name == "nt" else ""
    found = os.environ.get("NOUS_RUSTC" if lang == "rust" else "NOUS_BLOOD") or shutil.which(name)
    if not found:
        home = Path.home() / (".cargo" if lang == "rust" else ".blood") / "bin" / (name + exe)
        found = str(home) if home.exists() else None
    _tools[lang] = found
    return found


def need_tool(lang, line):
    tool = find_tool(lang)
    if tool:
        return tool
    if "pyodide" in sys.modules or sys.platform == "emscripten":
        raise nous.NousError(f"Ο κώδικας {NATIVE_NAME[lang]} δεν τρέχει μέσα στον browser. Άνοιξε το πρόγραμμα "
                             "στην έκδοση προγράμματος του Κόμβου ή γράψε στο cmd: nous πρόγραμμα.nous", line)
    raise nous.NousError(f"Για κώδικα {NATIVE_NAME[lang]} χρειάζεται ο compiler της. Γράψε μία φορά: "
                         f"εγκατάσταση(\"{lang}\")", line)


def tool_version(tool):
    try:
        with nous.trusted():
            return subprocess.run([tool, "--version"], capture_output=True, text=True, errors="replace").stdout.strip()
    except OSError:
        return "?"


C_SCALAR = {"int8_t": ctypes.c_int8, "int16_t": ctypes.c_int16, "int32_t": ctypes.c_int32, "int64_t": ctypes.c_int64,
            "uint8_t": ctypes.c_uint8, "uint16_t": ctypes.c_uint16, "uint32_t": ctypes.c_uint32,
            "uint64_t": ctypes.c_uint64, "size_t": ctypes.c_size_t, "intptr_t": ctypes.c_ssize_t,
            "double": ctypes.c_double, "float": ctypes.c_float, "bool": ctypes.c_bool}
RUST_C = {"i8": "int8_t", "i16": "int16_t", "i32": "int32_t", "i64": "int64_t", "isize": "intptr_t",
          "u8": "uint8_t", "u16": "uint16_t", "u32": "uint32_t", "u64": "uint64_t", "usize": "size_t",
          "f32": "float", "f64": "double", "bool": "bool"}
NUMPY = {"int8_t": "int8", "int16_t": "int16", "int32_t": "int32", "int64_t": "int64", "uint8_t": "uint8",
         "uint16_t": "uint16", "uint32_t": "uint32", "uint64_t": "uint64", "double": "float64", "float": "float32",
         "size_t": "uintp", "intptr_t": "intp", "bool": "bool"}


class Param:
    """Μια παράμετρος όπως τη βλέπει η C: ένας αριθμός, ή μια λίστα (δείκτης και μήκος), ή ένα κείμενο."""

    def __init__(self, name, ctype, kind="scalar", mutable=False):
        self.name, self.ctype, self.kind, self.mutable = name, ctype, kind, mutable

    def convert(self, value, fname, keep):
        if self.kind == "scalar":
            if self.ctype == "bool":
                return bool(value)
            if self.ctype in ("double", "float"):
                if not isinstance(value, (int, float)) or isinstance(value, bool):
                    raise human(TypeError, f"Η «{fname}» θέλει αριθμό στο «{self.name}», όχι {nous_type(value)}.")
                return float(value)
            if not isinstance(value, int) and not (hasattr(value, "__index__") and not isinstance(value, float)):
                raise human(TypeError, f"Η «{fname}» θέλει ακέραιο στο «{self.name}», όχι {nous_type(value)}.")
            value = int(value)
            bits = ctypes.sizeof(C_SCALAR[self.ctype]) * 8
            low, high = (0, 2 ** bits - 1) if self.ctype.startswith(("u", "size")) else (-2 ** (bits - 1), 2 ** (bits - 1) - 1)
            if not low <= value <= high:
                raise human(OverflowError, f"Ο αριθμός {value} δεν χωράει στο «{self.name}» της «{fname}» ({low} ως {high}).")
            return value
        if self.kind == "text":
            if isinstance(value, str):
                value = value.encode("utf-8")
            if not isinstance(value, (bytes, bytearray)):
                raise human(TypeError, f"Η «{fname}» θέλει κείμενο στο «{self.name}», όχι {nous_type(value)}.")
            buf = (ctypes.c_uint8 * max(1, len(value))).from_buffer_copy(bytes(value) or b"\0")
            keep.append(buf)
            return [buf, len(value)]
        # λίστα
        c = C_SCALAR[self.ctype]
        if hasattr(value, "ctypes") and hasattr(value, "dtype") and str(value.dtype) == NUMPY[self.ctype] \
                and value.ndim == 1 and value.flags["C_CONTIGUOUS"] and (value.flags["WRITEABLE"] or not self.mutable):
            return [value.ctypes.data_as(ctypes.POINTER(c)), len(value)]   # numpy: χωρίς αντιγραφή
        if isinstance(value, (str, bytes)) or not hasattr(value, "__len__"):
            raise human(TypeError, f"Η «{fname}» θέλει λίστα στο «{self.name}», όχι {nous_type(value)}.")
        items = list(value)
        try:
            buf = (c * max(1, len(items)))(*items)
        except TypeError:
            raise human(TypeError, f"Η λίστα στο «{self.name}» της «{fname}» πρέπει να έχει μόνο "
                            + (("αριθμούς." if self.ctype in ("double", "float") else "ακέραιους.") if nous.LANG == "el"
                               else ("numbers." if self.ctype in ("double", "float") else "integers."))) from None
        keep.append(buf)
        if self.mutable and isinstance(value, list):
            keep.append((value, buf, len(items)))
        return [buf, len(items)]

    def argtypes(self):
        if self.kind == "scalar":
            return [C_SCALAR[self.ctype]]
        return [ctypes.POINTER(C_SCALAR["uint8_t" if self.kind == "text" else self.ctype]), ctypes.c_size_t]


def human(kind, text):
    e = kind(text)
    e.nous_msg = True
    return e


def nous_type(v):
    names = ({bool: "λογικό", int: "ακέραιο", float: "δεκαδικό", str: "κείμενο", list: "λίστα", dict: "λεξικό",
              type(None): "τίποτα"} if nous.LANG == "el" else
             {bool: "a bool", int: "an int", float: "a float", str: "text", list: "a list", dict: "a dict", type(None): "None"})
    return names.get(type(v), "«" + type(v).__name__ + "»")


class NativeFn:
    """Μια συνάρτηση Rust ή Blood που την καλείς σαν συνάρτηση της Νους."""

    def __init__(self, unit, name, params, ret, ret_list=None):
        self.unit, self.__name__, self.params, self.ret, self.ret_list = unit, name, params, ret, ret_list
        self.__qualname__ = name
        self.__doc__ = f"Συνάρτηση {NATIVE_NAME[unit.lang]}: {name}"

    def __repr__(self):
        return f"<συνάρτηση {NATIVE_NAME[self.unit.lang]} {self.__name__}>"

    def __call__(self, *args):
        if len(args) != len(self.params):
            raise human(TypeError, f"Η «{self.__name__}» θέλει {len(self.params)} τιμές, όχι {len(args)}.")
        keep, flat = [], []
        for p, a in zip(self.params, args):
            flat += [p.convert(a, self.__name__, keep)] if p.kind == "scalar" else p.convert(a, self.__name__, keep)
        return self.unit.call(self, flat, keep)


class NativeUnit:
    def __init__(self, lang, code, line):
        self.lang, self.code, self.line = lang, code, line
        self.lib, self.fns, self.trap = None, {}, None

    def fail(self, msg, code_line=None):
        where = self.line + code_line if code_line else self.line
        raise nous.NousError(f"Λάθος στον κώδικα {NATIVE_NAME[self.lang]}: {msg}", where)

    def build(self, files, cmd, out_name, tool):
        """Τρέχει τον compiler σε έναν προσωρινό φάκελο και φυλάει τη βιβλιοθήκη. Επιστρέφει (βιβλιοθήκη, ό,τι άλλο)."""
        ext = ".dll" if os.name == "nt" else ".dylib" if sys.platform == "darwin" else ".so"
        key = hashlib.sha256(("\0".join(f"{k}\0{v}" for k, v in sorted(files.items())) + " ".join(cmd)
                              + tool_version(tool) + sys.platform).encode()).hexdigest()[:24]
        with nous.trusted():
            d = cache_dir()
            lib, side = d / f"{self.lang[0]}{key}{ext}", d / f"{self.lang[0]}{key}.txt"
            if not lib.exists():
                with _native_lock:
                    if not lib.exists():
                        tmp = Path(tempfile.mkdtemp(prefix="nous3-" + self.lang + "-"))
                        try:
                            for name, text in files.items():
                                (tmp / name).write_text(text, "utf-8")
                            try:
                                r = subprocess.run([tool, *cmd], cwd=tmp, capture_output=True, text=True, errors="replace")
                            except OSError as e:
                                raise nous.NousError(f"Δεν ξεκινάει ο compiler της {NATIVE_NAME[self.lang]} "
                                                     f"({e.strerror or e}).", self.line) from None
                            out = tmp / (out_name + ext)
                            if r.returncode != 0 or not out.exists():
                                self.compile_error(r.stdout + "\n" + r.stderr)
                            extra = tmp / "nous.h"
                            side.write_text(extra.read_text("utf-8") if extra.exists() else "", "utf-8")
                            shutil.move(str(out), str(lib))
                        finally:
                            shutil.rmtree(tmp, ignore_errors=True)
            return ctypes.CDLL(str(lib)), side.read_text("utf-8") if side.exists() else ""


# ---- Rust

RUST_SIG = re.compile(r"^pub[ \t]+fn[ \t]+([^\W\d]\w*)[ \t]*(<)?", re.M)
RUST_HEAD = '''#![allow(dead_code, unused, non_snake_case)]
use std::cell::RefCell;
thread_local! { static NOUS_ERR: RefCell<Vec<u8>> = RefCell::new(Vec::new()); }
static NOUS_HOOK: std::sync::Once = std::sync::Once::new();
fn nous_guard<T: Default, F: FnOnce() -> T>(f: F) -> T {
    NOUS_HOOK.call_once(|| std::panic::set_hook(Box::new(|info| {
        let msg = if let Some(s) = info.payload().downcast_ref::<&str>() { s.to_string() }
                  else if let Some(s) = info.payload().downcast_ref::<String>() { s.clone() } else { String::from("panic") };
        let at = info.location().map(|l| format!("{}:{}", l.file(), l.line())).unwrap_or_default();
        NOUS_ERR.with(|e| *e.borrow_mut() = format!("{}\\n{}", at, msg).into_bytes());
    })));
    match std::panic::catch_unwind(std::panic::AssertUnwindSafe(f)) {
        Ok(v) => v,
        Err(_) => T::default(),
    }
}
#[no_mangle] pub extern "C" fn nous_err_len() -> usize { NOUS_ERR.with(|e| e.borrow().len()) }
#[no_mangle] pub extern "C" fn nous_err_take(out: *mut u8) {
    NOUS_ERR.with(|e| { let mut e = e.borrow_mut(); unsafe { std::ptr::copy_nonoverlapping(e.as_ptr(), out, e.len()); } e.clear(); })
}
'''
RUST_HEAD_LINES = RUST_HEAD.count("\n")


def split_top(text, sep=","):
    out, depth, cur = [], 0, ""
    for ch in text:
        depth += ch in "<([" and 1 or ch in ">)]" and -1 or 0
        if ch == sep and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    return [x.strip() for x in out]


def rust_signature(code, start):
    """Από «pub fn όνομα(...) -> τύπος {» βγάζει τις παραμέτρους και τον τύπο που επιστρέφει."""
    i = code.index("(", start)
    depth, j = 0, i
    while j < len(code):
        depth += code[j] == "(" and 1 or code[j] == ")" and -1 or 0
        if depth == 0:
            break
        j += 1
    params = split_top(code[i + 1:j])
    rest = code[j + 1:]
    stop = min([k for k in (rest.find("{"), rest.find(" where ")) if k >= 0] or [len(rest)])
    ret = rest[:stop].strip()
    ret = ret[2:].strip() if ret.startswith("->") else "()"
    return params, ret


def rust_type(t):
    t = re.sub(r"\s+", " ", t.strip()).replace("& ", "&").replace("&'static ", "&")
    t = re.sub(r"&'\w+ ", "&", t)
    if t in RUST_C:
        return "scalar", RUST_C[t], False
    if t in ("&str", "String", "&String"):
        return "text", "uint8_t", False
    m = re.fullmatch(r"&(mut )?\[(\w+)\]", t) or re.fullmatch(r"&(mut )?Vec ?< ?(\w+) ?>", t)
    if m and m[2] in RUST_C:
        return "list", RUST_C[m[2]], bool(m[1])
    m = re.fullmatch(r"Vec ?< ?(\w+) ?>", t)
    if m and m[1] in RUST_C:
        return "vec", RUST_C[m[1]], False
    return None


class RustUnit(NativeUnit):
    def load(self, names):
        tool = need_tool("rust", self.line)
        sigs, wrap = [], []
        for m in RUST_SIG.finditer(self.code):
            name, generic = m[1], m[2]
            if generic:
                self.fail(f"η «{name}» έχει γενικούς τύπους (<...>). Γράψε συγκεκριμένους, π.χ. i64 ή f64.",
                          self.code[:m.start()].count("\n") + 1)
            params, ret = rust_signature(self.code, m.end())
            sigs.append((name, params, ret, self.code[:m.start()].count("\n") + 1))
        rust_c = {v: k for k, v in RUST_C.items()}
        for idx, (name, params, ret, at) in enumerate(sigs):
            ps, args, call, pre = [], [], [], []
            for k, p in enumerate(params):
                if ":" not in p:
                    self.fail(f"δεν καταλαβαίνω την παράμετρο «{p}» της «{name}».", at)
                pname, ptype = p.split(":", 1)
                pname = pname.replace("mut ", "").strip()
                kind = rust_type(ptype)
                if not kind or kind[0] == "vec" and ptype.strip().startswith("&"):
                    self.fail(f"ο τύπος «{ptype.strip()}» του «{pname}» στην «{name}» δεν περνάει από τη Νους. "
                              "Γίνονται: i64, f64, bool (και οι άλλοι αριθμοί), &str, String, &[i64], &mut [f64], Vec<i64>.", at)
                kind, ctype, mutable = kind
                rt = rust_c[ctype]
                if kind == "scalar":
                    ps.append(Param(pname, ctype))
                    args.append(f"a{k}: {rt}")
                    call.append(f"a{k}")
                    continue
                ps.append(Param(pname, ctype, "text" if kind == "text" else "list", mutable))
                ptr = "*mut" if mutable else "*const"
                args.append(f"p{k}: {ptr} {rt}, n{k}: usize")
                if mutable:
                    pre.append(f"let a{k}: &mut [{rt}] = if n{k} == 0 {{ &mut [] }} else {{ unsafe {{ std::slice::from_raw_parts_mut(p{k}, n{k}) }} }};")
                else:
                    pre.append(f"let a{k}: &[{rt}] = if n{k} == 0 {{ &[] }} else {{ unsafe {{ std::slice::from_raw_parts(p{k}, n{k}) }} }};")
                pt = ptype.strip()
                if kind == "text":
                    pre.append(f"let a{k} = std::str::from_utf8(a{k}).unwrap();")
                    call.append(f"a{k}.to_string()" if pt == "String" else f"&a{k}.to_string()" if pt == "&String" else f"a{k}")
                elif kind == "vec":
                    call.append(f"a{k}.to_vec()")
                elif pt.startswith("&mut Vec") or pt.startswith("&Vec"):
                    self.fail(f"γράψε «&[{rt}]» ή «&mut [{rt}]» αντί για «{pt}» στην «{name}».", at)
                else:
                    call.append(f"a{k}")
            rk = rust_type(ret) if ret != "()" else ("void", None, False)
            if not rk or rk[0] == "list":
                self.fail(f"η «{name}» επιστρέφει «{ret}», που δεν περνάει από τη Νους. Γίνονται: αριθμοί, bool, "
                          "String και Vec<i64> / Vec<f64>.", at)
            body = f"{name}({', '.join(call)})"
            pre_s = " ".join(pre)
            if rk[0] == "void":
                wrap.append(f"#[no_mangle] pub extern \"C\" fn nous_w{idx}({', '.join(args)}) {{ nous_guard(|| {{ {pre_s} {body}; }}) }}")
                fn = NativeFn(self, name, ps, None)
            elif rk[0] == "scalar":
                rt = rust_c[rk[1]]
                wrap.append(f"#[no_mangle] pub extern \"C\" fn nous_w{idx}({', '.join(args)}) -> {rt} {{ nous_guard(|| {{ {pre_s} {body} }}) }}")
                fn = NativeFn(self, name, ps, rk[1])
            else:  # String ή Vec: γυρίζει δείκτη και μήκος, η Python το αντιγράφει και το ελευθερώνει
                rt = "u8" if rk[0] == "text" else rust_c[rk[1]]
                conv = ".into_bytes()" if rk[0] == "text" else ""
                args.append("out_n: *mut usize")
                wrap.append(f"#[no_mangle] pub extern \"C\" fn nous_w{idx}({', '.join(args)}) -> *mut {rt} {{ "
                            f"let v: Vec<{rt}> = nous_guard(|| {{ {pre_s} {body}{conv} }}); "
                            f"let b = v.into_boxed_slice(); unsafe {{ *out_n = b.len(); }} Box::into_raw(b) as *mut {rt} }}")
                fn = NativeFn(self, name, ps, "text" if rk[0] == "text" else rk[1], ret_list=rt)
            fn.cname = f"nous_w{idx}"
            self.fns[name] = fn
        frees = {f.ret_list for f in self.fns.values() if f.ret_list}
        for rt in frees:
            wrap.append(f"#[no_mangle] pub extern \"C\" fn nous_free_{rt}(p: *mut {rt}, n: usize) {{ "
                        f"unsafe {{ drop(Box::from_raw(std::slice::from_raw_parts_mut(p, n))); }} }}")
        src = RUST_HEAD + self.code + "\n" + "\n".join(wrap) + "\n"
        self.user_lines = self.code.count("\n") + 1
        cmd = ["--edition", "2021", "--crate-type", "cdylib", "--crate-name", "nousrs", "-C", "opt-level=3",
               "-C", "overflow-checks=on", "-C", "panic=unwind", "--error-format=short", "-o",
               "nousrs" + (".dll" if os.name == "nt" else ".dylib" if sys.platform == "darwin" else ".so"), "nous.rs"]
        self.lib, _ = self.build({"nous.rs": src}, cmd, "nousrs", tool)
        self.lib.nous_err_len.restype = ctypes.c_size_t
        self.lib.nous_err_take.argtypes = [ctypes.c_char_p]
        for fn in self.fns.values():
            c = getattr(self.lib, fn.cname)
            c.argtypes = [t for p in fn.params for t in p.argtypes()] + ([ctypes.POINTER(ctypes.c_size_t)] if fn.ret_list else [])
            c.restype = (ctypes.POINTER(C_SCALAR["uint8_t" if fn.ret == "text" else fn.ret]) if fn.ret_list
                         else C_SCALAR[fn.ret] if fn.ret else None)
            fn.c = c
            if fn.ret_list:
                fn.free = getattr(self.lib, "nous_free_" + fn.ret_list)
                fn.free.argtypes = [c.restype, ctypes.c_size_t]
        return [self.fns[n] for n in names]

    def compile_error(self, out):
        for ln in out.splitlines():
            m = re.match(r"nous\.rs:(\d+):(\d+): (error(?:\[\w+\])?): (.*)", ln.strip())
            if m:
                at = int(m[1]) - RUST_HEAD_LINES
                self.fail(m[4], at if 1 <= at <= self.code.count("\n") + 1 else None)
        lines = [ln for ln in out.splitlines() if ln.strip() and not ln.startswith("warning")]
        self.fail((lines or ["ο rustc δεν τον δέχτηκε"])[0][:300])

    def call(self, fn, flat, keep):
        if fn.ret_list:
            n = ctypes.c_size_t()
            r = fn.c(*flat, ctypes.byref(n))
        else:
            r = fn.c(*flat)
        size = self.lib.nous_err_len()
        if size:
            buf = ctypes.create_string_buffer(size)
            self.lib.nous_err_take(buf)
            if fn.ret_list and r:
                fn.free(r, n.value)
            at, _, msg = buf.raw.decode("utf-8", "replace").partition("\n")
            line = None
            m = re.match(r".*nous\.rs:(\d+)$", at)
            if m and 1 <= int(m[1]) - RUST_HEAD_LINES <= self.user_lines:
                line = self.line + int(m[1]) - RUST_HEAD_LINES
            raise panic_error(msg, line, "Rust")
        for item in keep:
            if isinstance(item, tuple):
                v, buf, count = item
                v[:] = list(buf)[:count]
        if fn.ret_list:
            data = r[:n.value]
            fn.free(r, n.value)
            return bytes(data).decode("utf-8") if fn.ret == "text" else data
        return r


def panic_error(msg, line, lang):
    where = f" (γραμμή {line}, στον κώδικα {lang})" if line else f" (στον κώδικα {lang})"
    m = re.match(r"index out of bounds: the len is (\d+) but the index is (\d+)", msg)
    if m:
        kind, text = IndexError, f"Ζήτησες τη θέση {m[2]}, αλλά η λίστα έχει {m[1]} στοιχεία."
    elif "divide by zero" in msg or "divisor of zero" in msg or msg == "division_by_zero":
        kind, text = ZeroDivisionError, "Διαίρεση με το μηδέν."
    elif "with overflow" in msg or msg == "integer_overflow":
        kind, text = OverflowError, "Ο αριθμός έγινε πολύ μεγάλος για τον τύπο του (υπερχείλιση)."
    elif msg in ("bounds_check",):
        kind, text = IndexError, "Ζήτησες θέση που δεν υπάρχει στη λίστα."
    elif msg.startswith("assertion") or msg == "assertion_failed":
        kind, text = AssertionError, f"Ο έλεγχος assert απέτυχε: {msg}" if lang == "Rust" else "Ο έλεγχος assert απέτυχε."
    else:
        kind, text = RuntimeError, f"Η {lang} σταμάτησε: {msg}"
    e = kind(text + where)
    e.nous_msg = True
    return e


# ---- Blood

BLOOD_FN = re.compile(r"^(pub[ \t]+fn[ \t]+([^\W\d]\w*))", re.M)
BLOOD_EXTERN = re.compile(r"^extern\s+(.+?)\s*\b(nousb_\w+)\s*\((.*?)\);", re.M)


class BloodUnit(NativeUnit):
    def load(self, names):
        tool = need_tool("blood", self.line)
        code = BLOOD_FN.sub(lambda m: f'@export("nousb_{m[2]}") {m[1]}', self.code)
        key = hashlib.sha256(code.encode()).hexdigest()[:8]
        prefix = "nb" + key
        files = {"package.blood": 'Package {\n    name: "nousb"\n    ffi: Ffi { symbols: ["nousb_*"] }\n}\n',
                 "nousb.blood": "namespace nousb\n" + code + "\n"}
        out = "nousb"
        cmd = ["build", "nousb", "--release", "--offline", "--emit", "cdylib", "--rt-prefix", prefix,
               "--emit-header", "nous.h", "-o", out + (".dll" if os.name == "nt" else ".dylib" if sys.platform == "darwin" else ".so")]
        self.lib, header = self.build(files, cmd, out, tool)
        self.trap = getattr(self.lib, prefix + "_last_trap_code")
        self.trap.restype = ctypes.c_int32
        self.trap_msg = getattr(self.lib, prefix + "_last_trap_msg")
        self.trap_msg.restype = ctypes.c_char_p
        for m in BLOOD_EXTERN.finditer(header):
            ret, cname, params = m[1].strip(), m[2], m[3].strip()
            name = cname[len("nousb_"):]
            ps, parts = [], [p.strip() for p in params.split(",")] if params and params != "void" else []
            k = 0
            while k < len(parts):
                p = parts[k]
                pm = re.fullmatch(r"(const\s+)?(\w+)\s*\*\s*(\w+)_ptr", p)
                if pm and k + 1 < len(parts) and parts[k + 1].endswith("_len") and pm[2] in C_SCALAR:
                    ps.append(Param(pm[3], pm[2], "list", not pm[1]))
                    k += 2
                    continue
                sm = re.fullmatch(r"(\w+)\s+(\w+)", p)
                if not sm or sm[1] not in C_SCALAR:
                    ps = None
                    break
                ps.append(Param(sm[2], sm[1]))
                k += 1
            if ps is None or ret != "void" and ret not in C_SCALAR:
                at = self.code[:self.code.find("fn " + name)].count("\n") + 1
                self.fail(f"η «{name}» έχει τύπους που δεν περνάνε από τη Νους. Γίνονται: αριθμοί (i64, u64, f64...), "
                          "bool, [i64] / [f64] / mut [f64] και [u8] για κείμενο.", at)
            for p in ps:   # [u8] που δεν αλλάζει: δέχεται και κείμενο
                if p.kind == "list" and p.ctype == "uint8_t" and not p.mutable:
                    p.kind = "text"
            fn = NativeFn(self, name, ps, None if ret == "void" else ret)
            fn.c = getattr(self.lib, cname)
            fn.c.argtypes = [t for p in ps for t in p.argtypes()]
            fn.c.restype = None if ret == "void" else C_SCALAR[ret]
            self.fns[name] = fn
        missing = [n for n in names if n not in self.fns]
        if missing:
            self.fail(f"δεν βρήκα τη «{missing[0]}» στη βιβλιοθήκη που έφτιαξε η Blood.")
        return [self.fns[n] for n in names]

    def compile_error(self, out):
        text = [ln for ln in out.splitlines() if ln.strip()]
        for ln in text:
            m = re.search(r"(?:rejected|error)\s*(\w+)?:?\s*(.*?)\s*(?:\(nousb\.blood\))?\s*at nousb\.blood:(\d+)", ln)
            if m:
                msg = m[2] or m[1] or ln
                if "non-ASCII" in msg:
                    msg = ("η Blood δέχεται μόνο λατινικά γράμματα στα ονόματα· τα ελληνικά μπαίνουν μόνο σε κείμενα "
                           "και σχόλια. Γράψε π.χ. «diplo» αντί για «διπλό».")
                self.fail(msg, int(m[3]) - 1 if int(m[3]) > 1 else None)
        self.fail((text or ["η Blood δεν τον δέχτηκε"])[0][:300])

    def call(self, fn, flat, keep):
        r = fn.c(*flat)
        code = self.trap()
        if code:
            msg = (self.trap_msg() or b"").decode("utf-8", "replace")
            m, at = re.match(r"trap: (\w+)", msg), re.search(r"at nousb\.blood:(\d+)", msg)
            kind = m[1] if m else msg
            line = self.line + int(at[1]) - 1 if at and int(at[1]) > 1 else None
            raise panic_error(kind, line, "Blood")
        for item in keep:
            if isinstance(item, tuple):
                v, buf, count = item
                v[:] = list(buf)[:count]
        return r


_units = {}


def native_block(lang, code, line, names):
    """Ένα μπλοκ rust: ή blood: του προγράμματος. Επιστρέφει τις συναρτήσεις του με τη σειρά των ονομάτων."""
    key = (lang, code)
    unit = _units.get(key)
    if unit is None:
        unit = (RustUnit if lang == "rust" else BloodUnit)(lang, code, line)
        fns = unit.load(names)
        _units[key] = unit
    else:
        fns = [unit.fns[n] for n in names]
    return tuple(fns) if len(fns) != 1 else (fns[0],)


def install_native(lang):
    """Βάζει τον compiler της Rust (rustup) ή της Blood με τον επίσημο εγκαταστάτη τους."""
    name = NATIVE_NAME[lang]
    tool = find_tool(lang)
    if tool:
        print(f"Υπάρχει ήδη ο compiler της {name}: {tool_version(tool) or tool}")
        return True
    if lang == "rust":
        if os.name == "nt":
            import urllib.request
            exe = Path(tempfile.gettempdir()) / "rustup-init.exe"
            print("Κατεβάζω το rustup-init.exe από το https://win.rustup.rs …")
            with nous.trusted():
                urllib.request.urlretrieve("https://win.rustup.rs/x86_64", exe)
                cmd = [str(exe), "-y", "--profile", "minimal", "--default-host", "x86_64-pc-windows-gnu"]
                r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        else:
            print("$ curl https://sh.rustup.rs | sh -s -- -y --profile minimal")
            with nous.trusted():
                r = subprocess.run(["sh", "-c", "curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | "
                                    "sh -s -- -y --profile minimal"], capture_output=True, text=True, errors="replace")
    else:
        if os.name == "nt":
            raise NousError("Στα Windows η Blood είναι ακόμα πειραματική. Οι οδηγίες της: "
                            "https://github.com/anomalyco/blood/blob/dev/docs/windows-bootstrap.md")
        print("$ curl -fsSL https://blood-lang.org/install.sh | sh")
        with nous.trusted():
            r = subprocess.run(["sh", "-c", "curl -fsSL https://blood-lang.org/install.sh | sh"],
                               capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise NousError(f"Δεν μπήκε ο compiler της {name}: " + ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1][:200])
    _tools.pop(lang, None)
    if not find_tool(lang):
        raise NousError(f"Ο εγκαταστάτης της {name} τελείωσε, αλλά δεν βρίσκω τον compiler. Άνοιξε νέο παράθυρο cmd και ξαναδοκίμασε.")
    print(f"Έτοιμο: ο κώδικας {name} τρέχει πια μέσα στην Ichor. Ξανάτρεξε το πρόγραμμά σου.")
    return True
