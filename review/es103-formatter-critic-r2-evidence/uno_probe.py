#!/usr/bin/env python3
"""Independent channel: one fresh Calc doc per code, cell value via setValue, getString."""
import os, subprocess, sys, tempfile, time, json, uno
from com.sun.star.beans import PropertyValue
from com.sun.star.lang import Locale
codes = json.loads(sys.argv[1])
tmp = tempfile.mkdtemp(prefix="uno-", dir="/tmp/es103-fc2")
pipe = "crit%d" % os.getpid()
p = subprocess.Popen(["soffice", "--headless", "--invisible", "--norestore", "--nolockcheck",
     "-env:UserInstallation=file://" + tmp + "/profile", "--accept=pipe,name=%s;urp;" % pipe],
     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
try:
    l = uno.getComponentContext()
    r = l.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", l)
    for _ in range(240):
        try:
            ctx = r.resolve("uno:pipe,name=%s;urp;StarOffice.ComponentContext" % pipe); break
        except Exception:
            time.sleep(0.5)
    desk = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
    hp = PropertyValue(); hp.Name = "Hidden"; hp.Value = True
    for code in codes:
        doc = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, (hp,))
        nf = doc.NumberFormats; sh = doc.Sheets.getByIndex(0)
        try:
            k = nf.addNew(code, Locale("en", "US", ""))
        except Exception as e:
            print(json.dumps(code), "REJECTED", type(e).__name__); doc.close(True); continue
        out = []
        for row, v in enumerate((1234.5, -1234.5, 0.0)):
            c = sh.getCellByPosition(0, row); c.setValue(v); c.NumberFormat = k; out.append(c.getString())
        f = sh.getCellByPosition(1, 0); f.setFormula('=TEXT(1234.5;"%s")' % code.replace('"', '""'))
        print(json.dumps(code), json.dumps(out), "TEXT:", json.dumps(f.getString()))
        doc.close(True)
    desk.terminate()
finally:
    try: p.wait(timeout=60)
    except subprocess.TimeoutExpired: os.killpg(p.pid, 9)
