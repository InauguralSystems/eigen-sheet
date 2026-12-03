import os, sys, tempfile, json, time, hashlib
os.environ["TMPDIR"] = tempfile.tempdir = "/tmp/es103-fc/support"
sys.dont_write_bytecode = True
sys.path.insert(0, "/home/jon/src/wt/es103/tests")
import format_code_support_sample as fs
from format_code_one_sided import held_out_codes
from format_code_verdict import verdict
mode = sys.argv[1]
t0 = time.monotonic()
if mode == "builder-gen":
    seed, count, hide = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] == "hide"
    codes = fs.sample_codes(seed, count, hide)
    forced = [c for c in codes if c in held_out_codes()]
    print("seed=%d count=%d hide=%s forced-held-out=%d %s" % (seed, len(codes), hide, len(forced), json.dumps(forced, ensure_ascii=False)))
else:
    codes = json.load(open(sys.argv[2]))
    ex = fs.tsv_codes(False)
    assert all(verdict(c) == "SUPPORT" for c in codes) and not set(codes) & ex
    print("own-codes=%d" % len(codes))
print("sha=%s" % hashlib.sha256(json.dumps(codes, ensure_ascii=False).encode()).hexdigest()[:16], flush=True)
d = fs.check(codes, "/home/jon/src/wt/es103/sheet.eigs", save=sys.argv[-1])
print("examined=%d differ=%d seconds=%.1f" % (len(codes), d, time.monotonic() - t0))
