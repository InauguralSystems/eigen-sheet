import os, sys, tempfile, json, hashlib, time
os.environ["TMPDIR"] = tempfile.tempdir = "/tmp/es103-fc/sweep"
sys.dont_write_bytecode = True
sys.path.insert(0, "/home/jon/src/wt/es103/tests")
import format_code_one_sided as s
seed, count, sheet = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
codes = s.sample_codes(seed, count)
from format_code_verdict import verdict
import collections
print("seed=%d codes=%d sha=%s held-out=%d" % (seed, len(codes), hashlib.sha256(json.dumps(codes, ensure_ascii=False).encode()).hexdigest()[:16], len(s.held_out_codes())))
print("verdicts", collections.Counter(verdict(c) for c in codes))
rc = s.check(codes, sheet)
print("RESULT", rc)
sys.exit(int(rc != 0))
