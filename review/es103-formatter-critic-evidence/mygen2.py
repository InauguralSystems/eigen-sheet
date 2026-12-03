import sys, random, json
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/es103-fc/critic'); sys.path.insert(0, '/home/jon/src/wt/es103/tests')
from format_code_verdict import verdict
import format_code_support_sample as fs
NUM = ["0", "0", "#", "#", "?", "?", ".", ",", ",,", "%", "-", "$", "(", ")", " ", "E+", "E-", "e+", "E", '"x"', '" "', "\\ ", "\;", "\\-", ";", "[RED]", "[COLOR9]", "\t", "\u00a0", "\u200b", "YYYY", "MM", "D", "/", "."]
def gen(seed, count, excluded):
    rng = random.Random(seed); out = {}; tries = 0
    while len(out) < count and tries < 20_000_000:
        tries += 1
        code = "".join(rng.choice(NUM) for _ in range(rng.randrange(2, 13)))
        if code in excluded or code in out: continue
        if verdict(code) == "SUPPORT" and any(c in code for c in "0#?Y"):
            out[code] = None
    return list(out), tries
seed, count = int(sys.argv[1]), int(sys.argv[2])
codes, tries = gen(seed, count, fs.tsv_codes(False))
json.dump(codes, open(sys.argv[3], "w"), ensure_ascii=False)
print("seed", seed, "codes", len(codes), "tries", tries); print(codes[:80])
