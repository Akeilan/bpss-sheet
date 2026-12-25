# Run inside Spreadsheet (BPSS_TEST_SCRIPT): SR-61 — a link to a file asks before it opens,
# and the queries of a workbook just opened don't read their sources until the user has seen them.
import os
import sys
import tempfile
import time
import traceback

from gi.repository import Gtk

checks = []
ERRORS = []
_hook = sys.excepthook
sys.excepthook = lambda t, v, tb: (ERRORS.append("".join(traceback.format_exception(t, v, tb))), _hook(t, v, tb))


def check(name, cond, detail=""):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + repr(detail)), flush=True)


def pump(t=0.05):
    end = time.time() + t
    while time.time() < end:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        time.sleep(0.005)


from bpss_sheet import getdata_ui as G  # noqa: E402

ASKED = []
ANSWER = {"v": False}


def fake_confirm(text, title=""):
    ASKED.append((title, text))
    return ANSWER["v"]


win.dialogs.confirm = fake_confirm
win.dialogs.message = lambda text, title="": None
win.dialogs.info = lambda text, title="": None
tmp = tempfile.mkdtemp()
pump(0.3)
b = lambda: win.book  # noqa: E731

# ---- links
L = win.links
OPENED = []
L.opener = OPENED.append
target = os.path.join(tmp, "run-me.sh")
open(target, "w").write("#!/bin/sh\n")
win.path = os.path.join(tmp, "links.xlsx")
b().set_link(0, (0, 0, 0, 0), "run-me.sh", "", "", "")
b().set_input(0, 0, 0, "click")
b().set_link(0, (1, 0, 1, 0), "https://example.org/", "", "", "")
b().set_input(0, 1, 0, "web")
ASKED.clear()
L.follow(1, 0)
check("a web link opens without a question", OPENED == ["https://example.org/"] and not ASKED, (OPENED, ASKED))
ANSWER["v"] = False
L.follow(0, 0)
check("a link to a file asks first, naming it", ASKED and "run-me.sh" in ASKED[-1][1], ASKED)
check("and stays shut when the answer is no", len(OPENED) == 1, OPENED)
ANSWER["v"] = True
L.follow(0, 0)
check("and opens when the answer is yes", len(OPENED) == 2 and OPENED[-1].startswith("file://") and OPENED[-1].endswith("run-me.sh"), OPENED)
win.path = None

# ---- queries of a workbook just opened
csvp = os.path.join(tmp, "data.csv")
open(csvp, "w").write("Name,Qty\nA,1\n")
G.CsvDialog.run = lambda self: (setattr(self.buttons, "choice", "load"), Gtk.ResponseType.OK)[1]
res = G.from_text_csv(win, csvp)
pump(0.1)
s = res[0]
open(csvp, "w").write("Name,Qty\nA,1\nB,2\n")
ASKED.clear()
G.refresh_all(win)
pump()
check("a query made here refreshes without asking", not ASKED and b().tables(s)[0]["ref"] == (0, 0, 2, 1), (ASKED, b().tables(s)[0]["ref"]))
xl = os.path.join(tmp, "q.xlsx")
win.save_to(xl)
win.load(xl)
pump(0.2)
s = G.locate(b(), "data")[0]
open(csvp, "w").write("Name,Qty\nA,1\nB,2\nC,3\n")
ANSWER["v"] = False
ASKED.clear()
G.refresh_all(win)
pump()
check("opened from a file: Refresh All names the sources first", ASKED and csvp in ASKED[-1][1], ASKED)
check("and reads nothing when the answer is no", b().tables(s)[0]["ref"] == (0, 0, 2, 1), b().tables(s)[0]["ref"])
G.refresh_current(win)
check("a single refresh asks too", len(ASKED) == 2, ASKED)
ANSWER["v"] = True
G.refresh_all(win)
pump()
check("yes: the sources are read", b().tables(s)[0]["ref"] == (0, 0, 3, 1), b().tables(s)[0]["ref"])
ASKED.clear()
G.refresh_all(win)
check("and it doesn't ask again for this workbook", not ASKED, ASKED)

# ------------------------------------------------------------------ END
print("%d checks, %d failed" % (len(checks), sum(1 for _, ok in checks if not ok)), flush=True)
print("ERRORS IN CALLBACKS: %d" % len(ERRORS))
for e in ERRORS[:5]:
    print(e)
sys.stdout.flush()
os._exit(1 if ERRORS or any(not ok for _, ok in checks) else 0)
