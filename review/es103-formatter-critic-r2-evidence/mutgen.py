#!/usr/bin/env python3
"""Critic r2 generator: start from MEASURED TSV SUPPORT codes and edit them.

Arms (chosen uniformly):
  m  1-3 stacked token edits (insert / delete / swap / replace)
  j  splice sections of two SUPPORT codes across ';'
  a  quoted / escaped / bare prefixes and suffixes on one section
  i  interior literal (space, \;, "\\", " ", ";") next to . , E % in a numeric section
  d  unquoted $ placed at a new position (suffix, after a quote/backslash, before E/%/,)
  l  [$-409] put before a section (any body, any section index)
  c  case flips of every letter (dates, e, colour names)
  f  a numeric/literal section moved into section four
Neither builder sampler is used; verdict() only filters. Codes in the TSV are excluded.
Usage: mutgen.py TREE SEED COUNT OUT.json
"""
import json, os, random, sys
tree = sys.argv[1]
sys.path.insert(0, os.path.join(tree, "tests"))
sys.dont_write_bytecode = True
import format_code_calc as calc
from format_code_verdict import verdict, _split

seed, count, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
with open(calc.TSV, encoding="utf-8") as fh:
    rows = [calc.parse_record(l) for l in fh.read().split("\n")[1:] if l]
measured = {r[1] for r in rows}
base = sorted(c for c in measured if verdict(c) == "SUPPORT")
numeric = [c for c in base if any(ch in c for ch in "0#?")]
TOK = ["0", "#", "?", ".", ",", "%", "-", "+", "(", ")", " ", "  ", "$", "E+", "E-", "e+", "E",
       '"x"', '"each"', '" "', '""', '"$"', '";"', '"-"', '"E"', '"0"', '"#FMT"',
       "\\x", "\\$", "\\-", "\\ ", "\\0", "\;", "\\\\", "\\é", "\\€", "\\E", '\\"',
       "\t", " ", "​", "[RED]", "[COLOR7]", "[$-409]", " [blue]", ";", "/", "YY", "MM", "DD",
       "yy", "mm", "dd", "e-", "[red]", "[Green]"]
AFFIX = ['"x"', '"each"', '" "', '"$"', '"-"', "\\x", "\\$", "\\-", "\\(", "\\)", "\\é",
         "\\€", '"é€"', "\\ ", "\\\\", "(", ")", "-", "+", " ", "$", '""', " ", "\t"]
INTERIOR = [" ", "  ", "\;", '"\\"', '" "', '";"', "\\ ", "\\\\", '" ;"']

def toks(code):
    out, i = [], 0
    while i < len(code):
        ch = code[i]
        if ch == '"':
            e = code.find('"', i + 1); e = len(code) - 1 if e < 0 else e
            out.append(code[i:e + 1]); i = e + 1
        elif ch == "\\":
            out.append(code[i:i + 2]); i += 2
        elif ch == "[":
            e = code.find("]", i + 1); e = len(code) - 1 if e < 0 else e
            out.append(code[i:e + 1]); i = e + 1
        else:
            out.append(ch); i += 1
    return out

def edit(rng, t):
    op = rng.randrange(4)
    if op == 0 or len(t) < 2:
        t.insert(rng.randrange(len(t) + 1), rng.choice(TOK))
    elif op == 1:
        del t[rng.randrange(len(t))]
    elif op == 2:
        i = rng.randrange(len(t) - 1); t[i], t[i + 1] = t[i + 1], t[i]
    else:
        t[rng.randrange(len(t))] = rng.choice(TOK)

def secs_of(code):
    return _split(code) or [code]

def arm(rng):
    a = rng.choice("mjaidlcf")
    code = rng.choice(base)
    if a == "m":
        t = toks(code)
        for _ in range(rng.randrange(1, 4)):
            edit(rng, t)
        return a, "".join(t)
    if a == "j":
        pool = secs_of(code) + secs_of(rng.choice(base))
        return a, ";".join(rng.choice(pool) for _ in range(rng.randrange(2, 5)))
    if a == "a":
        s = secs_of(code); k = rng.randrange(len(s)); x = s[k]
        pre = "".join(rng.choice(AFFIX) for _ in range(rng.randrange(0, 3)))
        suf = "".join(rng.choice(AFFIX) for _ in range(rng.randrange(0, 3)))
        if x.lstrip(" ").startswith("[") and rng.random() < .7:
            e = x.find("]") + 1; x = x[:e] + pre + x[e:] + suf
        else:
            x = pre + x + suf
        s[k] = x
        return a, ";".join(s)
    if a in "id":
        code = rng.choice(numeric)
        t = toks(code)
        spots = [i for i, x in enumerate(t) if x in (".", ",", "E", "e", "%", "0", "#", "?")] or [0]
        i = rng.choice(spots) + rng.randrange(2)
        if a == "i":
            t.insert(i, rng.choice(INTERIOR))
        else:
            t.insert(i, rng.choice(("$", '""$', "\\\\$", "$ ", " $")))
        return a, "".join(t)
    if a == "l":
        s = secs_of(code); k = rng.randrange(len(s))
        s[k] = "[$-409]" + rng.choice(("", " ", "  ")) + s[k]
        return a, ";".join(s)
    if a == "c":
        return a, "".join(ch.swapcase() if rng.random() < .5 else ch for ch in code)
    s = secs_of(code)
    while len(s) < 3:
        s.append(rng.choice(("0", "-0", "0.0", '"z"')))
    s = s[:3] + [rng.choice(secs_of(rng.choice(base)))]
    return a, ";".join(s)

rng = random.Random(seed)
codes, tries = {}, 0
while len(codes) < count and tries < count * 5000:
    tries += 1
    k, c = arm(rng)
    if c and c not in measured and c not in codes and verdict(c) == "SUPPORT":
        codes[c] = k
kinds = {}
for k in codes.values():
    kinds[k] = kinds.get(k, 0) + 1
with open(out, "w", encoding="utf-8") as fh:
    json.dump(list(codes), fh, ensure_ascii=False)
print("mutgen seed=%d codes=%d tries=%d base=%d arms=%s" % (seed, len(codes), tries, len(base), dict(sorted(kinds.items()))))
