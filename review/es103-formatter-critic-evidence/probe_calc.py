"""Critic probe: Calc's display for Boolean formula cells under a format, and
TEXT() on a text argument, for SUPPORT codes."""
import os, sys, json, subprocess, tempfile, time, shutil
import uno
from com.sun.star.beans import PropertyValue
from com.sun.star.lang import Locale
def prop(n, v):
    p = PropertyValue(); p.Name = n; p.Value = v; return p
tmp = tempfile.mkdtemp(prefix="probe-", dir="/tmp/es103-fc")
pipe = "critic%d" % os.getpid()
env = dict(os.environ, LC_ALL="C.UTF-8", LANG="C.UTF-8")
proc = subprocess.Popen(["soffice", "--headless", "--invisible", "--norestore", "--nolockcheck",
    "-env:UserInstallation=file://" + os.path.join(tmp, "profile"), "--accept=pipe,name=%s;urp;" % pipe],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, start_new_session=True)
try:
    lctx = uno.getComponentContext()
    res = lctx.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", lctx)
    ctx = None
    for _ in range(240):
        try:
            ctx = res.resolve("uno:pipe,name=%s;urp;StarOffice.ComponentContext" % pipe); break
        except Exception:
            time.sleep(0.5)
    desk = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
    loc = Locale("en", "US", "")
    cases = json.load(open(sys.argv[1]))
    out = []
    for formula, code in cases:
        doc = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, (prop("Hidden", True),))
        nf = doc.NumberFormats; sh = doc.Sheets.getByIndex(0)
        cell = sh.getCellByPosition(0, 0)
        cell.setFormula(formula)
        if code is not None:
            try:
                k = nf.queryKey(code, loc, False)
                if k == -1: k = nf.addNew(code, loc)
            except Exception as e:
                out.append([formula, code, "REJECTED:" + type(e).__name__]); doc.close(True); continue
            cell.NumberFormat = k
        doc.calculateAll()
        out.append([formula, code, cell.getString()])
        doc.close(True)
    print(json.dumps(out, ensure_ascii=False, indent=0))
    desk.terminate()
finally:
    try: proc.wait(timeout=60)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, 9); proc.wait()
    shutil.rmtree(tmp, ignore_errors=True)
