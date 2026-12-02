"""Critic's own SUPPORT generator: random atom strings over verdict's terminal
alphabet, filtered by verdict()==SUPPORT, not in TSV. Independent of the
builder's candidate()."""
import sys, random, json
sys.dont_write_bytecode = True
sys.path.insert(0, '/home/jon/src/wt/es103/tests')
from format_code_verdict import verdict
import format_code_support_sample as fs

ATOMS = ["0", "0", "0", "#", "#", "?", ".", ".", ",", ",", "%", "/", "-", "-", "$", "+", "(", ")",
         " ", " ", "  ", "E+", "E-", "e+", "e-", "E", "e",
         '"x"', '"each"', '"E"', '" "', '"#FMT"', '"a;b"', '""', '"\\"',
         "\\x", "\;", "\\E", "\\ ", "\\0", "\\-", "\t", " ", "​",
         "YY", "YYYY", "M", "MM", "D", "DD", "yy", "yyyy", "m", "mm", "d", "dd",
         ";", ";", "[RED]", "[blue]", "[COLOR1]", "[COLOR64]", "[COLOR17]", "[ RED]", "[$-409]", "[Yellow]"]

def gen(seed, count, excluded):
    rng = random.Random(seed)
    out = {}
    tries = 0
    while len(out) < count and tries < 50_000_000:
        tries += 1
        n = rng.randrange(1, 11)
        code = "".join(rng.choice(ATOMS) for _ in range(n))
        if code in excluded or code in out:
            continue
        if verdict(code) == "SUPPORT":
            out[code] = None
    return list(out), tries

if __name__ == "__main__":
    seed, count = int(sys.argv[1]), int(sys.argv[2])
    codes, tries = gen(seed, count, fs.tsv_codes(False))
    json.dump(codes, open(sys.argv[3], "w"), ensure_ascii=False)
    print("seed", seed, "codes", len(codes), "tries", tries)
    import collections
    print(collections.Counter(min(len(c), 12) for c in codes))
