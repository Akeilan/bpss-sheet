# Run inside Spreadsheet (BPSS_TEST_SCRIPT): SR-12, numbers the program writes itself in a
# decimal-comma region. Run it twice, as tests/region_run.sh does: once with the Dutch region
# (BPSS_SHEET_REGION=nl_NL.UTF-8: decimal ",", thousands ".") and once with the US one. Goal Seek,
# Solver, the reports, Consolidate, the Analysis tools, the Data Model, Get Data and the Text
# Import Wizard put numbers in as numbers (0.125 never becomes 125, -2.5 never a formula); and
# scenario values, custom filters, conditional formats and validation bounds are kept in the
# file with a dot, as OOXML wants, while the dialogs show and take the region's own form.
import os
import re
import sys
import tempfile
import time
import traceback
import zipfile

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


from bpss_sheet import regional  # noqa: E402
from bpss_sheet import whatif_ui as W  # noqa: E402
from bpss_sheet import data2_ui, analysis_ui, text_ui, getdata_ui  # noqa: E402
from bpss_sheet.core import Book, put_value  # noqa: E402
from bpss_sheet.validation_ui import ValidationDialog  # noqa: E402

INFO = []
win.dialogs.info = lambda text, title="": INFO.append((title, text))
win.dialogs.message = lambda text, title="": INFO.append((title, text))
pump(0.3)
g = win.grid
b = win.book
S = g.sheet
DEC = regional.current()["decimal"]
WANT = os.environ.get("REGION_AUDIT_DECIMAL")
print("region decimal %r group %r" % (DEC, regional.current()["group"]), flush=True)
if WANT:
    check("the region is the one asked for (decimal %r)" % WANT, DEC == WANT, DEC)


def loc(t):
    """A number written with a dot, as this region types it."""
    return t.replace(".", DEC)


def sheet_xml(path, name="Sheet1"):
    """The XML of the sheet with this name, found through workbook.xml and its rels."""
    with zipfile.ZipFile(path) as z:
        wb = z.read("xl/workbook.xml").decode("utf-8")
        rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
        rid = re.search(r'<sheet [^>]*name="%s"[^>]*r:id="([^"]+)"' % name, wb).group(1)
        target = re.search(r'<Relationship [^>]*Id="%s"[^>]*Target="([^"]+)"' % rid, rels) or \
            re.search(r'<Relationship [^>]*Target="([^"]+)"[^>]*Id="%s"' % rid, rels)
        t = target.group(1).lstrip("/")
        return z.read(t if t.startswith("xl/") else "xl/" + t).decode("utf-8")


def sel(r1, c1, r2=None, c2=None):
    g.sel.ranges = [(r1, c1, r2 if r2 is not None else r1, c2 if c2 is not None else c1)]
    g.sel.active = (r1, c1)


# ---- the engine's own region-neutral setter
put_value(b, S, 20, 0, 0.125)
put_value(b, S, 21, 0, -2.5)
put_value(b, S, 22, 0, 2.5)
put_value(b, S, 23, 0, 7)
put_value(b, S, 24, 0, True)
put_value(b, S, 25, 0, "text")
check("put_value 0.125 is 0.125", b.value(S, 20, 0) == 0.125, b.value(S, 20, 0))
check("put_value -2.5 is a number, not a formula", b.value(S, 21, 0) == -2.5 and not b.is_formula(S, 21, 0), b.input(S, 21, 0))
check("put_value 2.5 is a number, not text", b.value(S, 22, 0) == 2.5, b.value(S, 22, 0))
check("put_value int and bool and text", (b.value(S, 23, 0), b.value(S, 24, 0), b.value(S, 25, 0)) == (7.0, True, "text"))
check("the formula bar shows 0.125 in the region's form", b.input(S, 20, 0) == loc("0.125"), b.input(S, 20, 0))
check("regional.num_text and parse_number", regional.num_text(0.125) == loc("0.125") and regional.parse_number(loc("2.5")) == 2.5
      and regional.parse_number("-2.5") == -2.5)

# ---- Goal Seek: A1 * 8 = 1 gives 0.125; A2 * 2 = -5 gives -2.5
b.set_input(S, 0, 0, "1")
b.set_input(S, 0, 1, "=A1*8")
b.set_input(S, 1, 0, "1")
b.set_input(S, 1, 1, "=A2*2")
sel(0, 1)
d = W.GoalSeekDialog(win)
d.to_value.set_text("1")
d.changing.set_text("A1")
err = d.apply()
d.d.destroy()
check("Goal Seek finds 0.125", err is None and abs(d.result[2] - 0.125) < 1e-9, (err, d.result))
st = W.GoalSeekStatus(win, d.result)
st.keep()
st.d.destroy()
check("Goal Seek keeps 0.125 (not 125)", abs(b.value(S, 0, 0) - 0.125) < 1e-9, b.value(S, 0, 0))
check("shown as " + loc("0.125"), b.input(S, 0, 0) == loc("0.125"), b.input(S, 0, 0))
sel(1, 1)
d = W.GoalSeekDialog(win)
d.to_value.set_text(loc("-5.0"))
d.changing.set_text("A2")
err = d.apply()
d.d.destroy()
check("Goal Seek takes the target in the region's form", err is None and abs(d.result[5] + 5) < 1e-9, (err, getattr(d, "result", None)))
st = W.GoalSeekStatus(win, d.result)
st.keep()
st.d.destroy()
v = b.value(S, 1, 0)
check("Goal Seek keeps -2.5 as a number, not a formula", isinstance(v, float) and abs(v + 2.5) < 1e-9 and not b.is_formula(S, 1, 0), b.input(S, 1, 0))

# ---- Consolidate decimal values (SUM and AVERAGE by position)
for r, (x, y) in enumerate([(0.125, 2.5), (1.75, -0.5)]):
    put_value(b, S, 30 + r, 10, x)
    put_value(b, S, 30 + r, 13, y)
data2_ui.consolidate_ranges(win, [(S, (30, 10, 31, 10)), (S, (30, 13, 31, 13))], "SUM", False, False, False, S, (40, 10))
check("Consolidate SUM 0.125 + 2.5 = 2.625", b.value(S, 40, 10) == 2.625, b.value(S, 40, 10))
check("Consolidate SUM 1.75 + -0.5 = 1.25", b.value(S, 41, 10) == 1.25, b.value(S, 41, 10))
data2_ui.consolidate_ranges(win, [(S, (30, 10, 31, 10)), (S, (30, 13, 31, 13))], "AVERAGE", False, False, False, S, (40, 12))
check("Consolidate AVERAGE 0.625 stays a number", b.value(S, 41, 12) == 0.625, b.value(S, 41, 12))
# labels that are decimal numbers stay numbers
b.set_input(S, 50, 10, "x")
put_value(b, S, 50, 11, 0.5)
b.set_input(S, 51, 10, "a")
put_value(b, S, 51, 11, 3.25)
data2_ui.consolidate_ranges(win, [(S, (50, 10, 51, 11))], "SUM", True, True, False, S, (55, 10))
check("Consolidate: a label 0.5 stays the number 0.5", b.value(S, 55, 11) == 0.5, b.value(S, 55, 11))
check("Consolidate: its value 3.25", b.value(S, 56, 11) == 3.25, b.value(S, 56, 11))

# ---- the Analysis tools and the Scenario / Solver reports write numbers as numbers
analysis_ui.write(win, [["n", 0.125], ["m", -2.5]], ("range", "P1"), "Descriptive Statistics")
check("Analysis output 0.125 and -2.5", b.value(S, 0, 16) == 0.125 and b.value(S, 1, 16) == -2.5 and not b.is_formula(S, 1, 16),
      (b.value(S, 0, 16), b.input(S, 1, 16)))

# ---- Scenarios: typed in the region's form, kept with a dot, shown as the number
b.set_scenarios(S, [{"name": "Low", "cells": [(0, 0, loc("0.375"))], "locked": True, "hidden": False}], "Add Scenario")
check("scenario values come back in the region's form", b.scenarios(S)[0]["cells"][0][2] == loc("0.375"), b.scenarios(S))
b.show_scenario(S, 0)
check("Show puts 0.375 in", b.value(S, 0, 0) == 0.375, b.value(S, 0, 0))
res = b.scenario_results(S, [(0, 1)])
check("Scenario Summary works it out as 3", res == [[3.0]], res)
ns = W.make_summary(win, S, [(0, 1)]) if hasattr(W, "make_summary") else None
if ns is not None:
    found = [b.value(ns, r, c) for r in range(12) for c in range(8)]
    check("the summary holds 0.375 and 3 as numbers", 0.375 in found and 3.0 in found, found)
    S = [k for k in range(b.sheet_count) if b.sheet_info(k)["name"] == "Sheet1"][0]
    g.set_sheet(S)
    win.sheet_changed()

# ---- a custom AutoFilter, a conditional format and a validation bound
for r, v in enumerate([1.5, 2.5, 3.5, 0.125]):
    put_value(b, S, 60 + r, 2, v)
b.set_input(S, 59, 2, "Val")
b.set_autofilter(S, (59, 2, 63, 2))
b.filter_column(S, 0, {"custom": [("greaterThan", loc("2.25"))], "and": True})
hidden = [b.row_hidden(S, r) for r in range(60, 64)] if hasattr(b, "row_hidden") else None
if hidden is not None:
    check("custom filter > 2.25 hides 1.5 and 0.125 only", hidden == [True, False, False, True], hidden)
af = b.autofilter(S) if hasattr(b, "autofilter") else None
if af:
    check("the filter dialog gets the region's form back", af["columns"][0]["custom"] == [("greaterThan", loc("2.25"))], af)
b.add_cf_rule(S, [(60, 2, 63, 2)], {"type": "cellIs", "operator": "greaterThan", "values": [loc("2.5")], "fill": 0xFF0000})
b.dv_set(S, [(70, 3, 75, 3)], {"kind": "decimal", "op": "between", "f1": loc("2.5"), "f2": loc("7.25"), "allow_blank": True,
                               "show_error": True, "style": "stop"})
check("validation takes 3,5 and refuses 8", b.dv_check(S, 70, 3, loc("3.5")) is None and b.dv_check(S, 70, 3, "8") is not None)
path = os.path.join(tempfile.mkdtemp(), "region.xlsx")
win.save_to(path)
x = sheet_xml(path)
check("the file keeps the scenario value 0.375", 'val="0.375"' in x, re.findall(r"<inputCells[^>]*>", x))
check("the file keeps the custom filter 2.25", re.search(r'<customFilter operator="greaterThan" val="2.25"/>', x), re.findall(r"<customFilter[^>]*>", x))
check("the file keeps the format rule 2.5", "<formula>2.5</formula>" in x, re.findall(r"<formula>[^<]*</formula>", x))
check("the file keeps the bounds 2.5 and 7.25", "<formula1>2.5</formula1>" in x and "<formula2>7.25</formula2>" in x,
      re.findall(r"<formula[12]>[^<]*</formula[12]>", x))
check("the file keeps 0.125 as 0.125", re.search(r"<v>0\.125</v>", x) is not None)
again = Book.open(path)
rule, _mixed, _same = again.dv_for_selection(S, (70, 3), [(70, 3, 70, 3)])
d = ValidationDialog(win, rule)
check("the dialog shows the bounds as %s and %s" % (loc("2.5"), loc("7.25")), (d.f1.get_text(), d.f2.get_text()) == (loc("2.5"), loc("7.25")),
      (d.f1.get_text(), d.f2.get_text()))
sp = d.spec()
d.destroy()
again.dv_set(S, [(70, 3, 75, 3)], sp)
p2 = os.path.join(tempfile.mkdtemp(), "region2.xlsx")
again.save(p2)
x2 = sheet_xml(p2)
check("OK without a change keeps 2.5 and 7.25 (not 25)", "<formula1>2.5</formula1>" in x2 and "<formula2>7.25</formula2>" in x2,
      re.findall(r"<formula[12]>[^<]*</formula[12]>", x2))
check("scenario read back in the region's form", again.scenarios(S)[0]["cells"][0][2] == loc("0.375"))

# ---- the Text Import Wizard starts from the region's separators and writes numbers as numbers
o = text_ui.Options()
check("the wizard's decimal separator is the region's", o.decimal == DEC, (o.decimal, o.thousands))
check("and its thousands separator", o.thousands == regional.current()["group"], o.thousands)
o.delims = ";"
line = ";".join([loc("0.125"), loc("-2.5"), "1" + regional.current()["group"] + "234" + DEC + "5", "abc"])
cells = o.cells([line])
text_ui.put(win, S, 80, 0, cells, "Text Import")
vals = [b.value(S, 80, c) for c in range(4)]
check("imported 0.125, -2.5, 1234.5 and text", vals == [0.125, -2.5, 1234.5, "abc"], vals)
check("-2.5 imported is not a formula", not b.is_formula(S, 80, 1), b.input(S, 80, 1))

# ---- Get Data writes its numbers as numbers
res = getdata_ui.Result(["a", "b"], [["0.125", "x"], ["-2.5", "y"]], ["number", "text"])
getdata_ui._write(win, S, 90, 0, res, "Load")
check("Get Data loads 0.125 and -2.5 as numbers", (b.value(S, 91, 0), b.value(S, 92, 0)) == (0.125, -2.5),
      (b.value(S, 91, 0), b.value(S, 92, 0)))

# ---- SR-35: the Data Model's hidden sheet keeps negative and decimal numbers as numbers
from bpss_sheet import model_ui  # noqa: E402
for r, row in enumerate([("Item", "Amount"), ("a", -5), ("b", 2.5), ("c", -0.125), ("d", "-7")]):
    for c, v in enumerate(row):
        if isinstance(v, str):
            b.set_input(S, 100 + r, 20 + c, v if (r == 0 or c == 0) else "'" + v)
        else:
            put_value(b, S, 100 + r, 20 + c, v)
b.create_table(S, (100, 20, 104, 21), True, "TableStyleMedium2")
fact = [t["name"] for t in b.tables(S) if t["ref"] == (100, 20, 104, 21)][0]
ms, rect = model_ui.build(win, fact)
got = [b.value(ms, r, 1) for r in range(1, 5)]
check("SR-35: the Data Model keeps -5, 2.5 and -0.125 as numbers", got[:3] == [-5.0, 2.5, -0.125], got)
check("SR-35: and text that looks like a number stays text", got[3] == "-7" and not b.is_formula(ms, 4, 1), (got[3], b.input(ms, 4, 1)))

# ---- SR-72: Get Data reads a text file's numbers with its own separators (the region's by default)
gtmp = tempfile.mkdtemp()
nlcsv = os.path.join(gtmp, "nl.csv")
open(nlcsv, "wb").write("Item;Amount;Code\r\na;1,5;007\r\nb;1.234,5;x\r\nc;-0,25;y\r\n".encode("utf-8"))
uscsv = os.path.join(gtmp, "us.csv")
open(uscsv, "wb").write("Item,Amount\r\na,1.5\r\nb,\"1,234.5\"\r\n".encode("utf-8"))
res = getdata_ui.read_csv({"path": nlcsv, "delimiter": ";", "decimal": ",", "thousands": "."})
check("SR-72: 1,5 / 1.234,5 / -0,25 read with a decimal comma are 1.5, 1234.5, -0.25",
      res.kinds[1] == "number" and [r[1] for r in res.rows] == ["1.5", "1234.5", "-0.25"], (res.kinds, res.rows))
res = getdata_ui.read_csv({"path": uscsv, "delimiter": ",", "decimal": ".", "thousands": ","})
check("SR-72: 1.5 / 1,234.5 read with a decimal point", res.kinds[1] == "number" and [r[1] for r in res.rows] == ["1.5", "1234.5"],
      (res.kinds, res.rows))
d = getdata_ui.CsvDialog(win, nlcsv)
check("SR-72: the dialog starts from the region's decimal separator", d.decimal.get_active_id() == DEC, d.decimal.get_active_id())
if DEC == ",":
    check("SR-72: and, here, from the semicolon", d.q["delimiter"] == ";", d.q["delimiter"])
d.delim.set_active_id(";")
d.decimal.set_active_id(",")
pump(0.05)
check("SR-72: the preview with a decimal comma", [r[1] for r in d.result.rows] == ["1.5", "1234.5", "-0.25"], d.result.rows)
q72 = dict(d.q)
res72 = d.result
d.decimal.set_active_id(".")
pump(0.05)
check("SR-72: choosing a decimal point reads 1,5 otherwise", [r[1] for r in d.result.rows] != ["1.5", "1234.5", "-0.25"], d.result.rows)
d.destroy()
getdata_ui._write(win, S, 120, 0, res72, "Load")
check("SR-72: loaded as the numbers 1.5, 1234.5, -0.25", [b.value(S, 121 + i, 1) for i in range(3)] == [1.5, 1234.5, -0.25],
      [b.value(S, 121 + i, 1) for i in range(3)])
check("SR-72: the code 007 stays text", b.value(S, 121, 2) == "007", b.value(S, 121, 2))
check("SR-72: the query keeps its separators for Refresh", q72.get("decimal") == "," and q72.get("thousands") == ".", q72)
res = getdata_ui.read_csv({"path": nlcsv, "delimiter": ";"})
if DEC == ",":
    check("SR-72: an older query without separators reads with the region's", [r[1] for r in res.rows] == ["1.5", "1234.5", "-0.25"], res.rows)

# ---- SR-39: CSV open picks the right separator; save writes full precision, safely
from bpss_sheet import window as Wmod  # noqa: E402
tmpd = tempfile.mkdtemp()
semi = os.path.join(tmpd, "semi.csv")
open(semi, "wb").write("Item;Amount\r\na;1,5\r\nb;2,25\r\nc;3\r\n".encode("cp1252"))
comma = os.path.join(tmpd, "comma.csv")
open(comma, "wb").write('Item,Amount\r\na,1.5\r\n"b,c",2.25\r\n'.encode("cp1252"))
check("SR-39: a semicolon file with decimal commas splits on ;", Wmod.csv_delimiter(open(semi).read(), semi) == ";")
# what csv.Sniffer read as comma-separated
check("SR-39: and so does one where every field is a decimal number",
      Wmod.csv_delimiter("1,5;2,25\r\n3,5;4,75\r\n") == ";" and Wmod.csv_delimiter("a;1,5\r\nb;2,5\r\n") == ";")
check("SR-39: a comma file splits on ,", Wmod.csv_delimiter(open(comma).read(), comma) == ",")
check("SR-39: a | separated file splits on |", Wmod.csv_delimiter("a|b\n1|2\n") == "|")
win.load(semi)
pump(0.2)
cb = win.book
check("SR-39: the semicolon file opens in two columns", (cb.display(0, 1, 0), cb.sheet_count) == ("a", 1) and cb.input(0, 1, 1) != "",
      [cb.input(0, 1, c) for c in range(3)])
if DEC == ",":
    check("SR-39: and 1,5 is the number 1.5 here", cb.value(0, 1, 1) == 1.5 and cb.value(0, 2, 1) == 2.25, (cb.value(0, 1, 1), cb.value(0, 2, 1)))
sepf = os.path.join(tmpd, "sep.csv")
open(sepf, "wb").write(b"sep=;\r\nx;y\r\n1;2\r\n")
win.load(sepf)
pump(0.2)
check("SR-39: a sep=; file opens without the sep line", [win.book.display(0, 0, c) for c in range(2)] == ["x", "y"],
      [win.book.display(0, 0, c) for c in range(2)])
win.new_book()
pump(0.1)
nb = win.book
put_value(nb, 0, 0, 0, 1.0 / 3)
put_value(nb, 0, 0, 1, 1234567.125)
nb.set_input(0, 0, 2, "text")
put_value(nb, 0, 1, 0, 0.5)
nb.set_number_format(0, [(1, 0, 1, 0)], "0%")
out = os.path.join(tmpd, "out.csv")
open(out, "wb").write(b"old contents")
os.chmod(out, 0o640)
win.save_csv(out, "csv")
raw = open(out, "rb").read().decode("cp1252").split("\r\n")
sep = regional.list_separator()
check("SR-39: a General number is written in full", raw[0].split(sep)[0] == loc("0.333333333333333"), raw[0])
check("SR-39: and 1234567.125 is not rounded", raw[0].split(sep)[1] == loc("1234567.125"), raw[0])
check("SR-39: a formatted number is written as it shows", raw[1].split(sep)[0] == "50%", raw[1])
check("SR-39: the file keeps its permissions", (os.stat(out).st_mode & 0o777) == 0o640, oct(os.stat(out).st_mode))
win.load(out)
pump(0.2)
check("SR-39: written and opened again in this region: the same 1/3", abs(win.book.value(0, 0, 0) - 1.0 / 3) < 1e-14, win.book.value(0, 0, 0))
# a write that fails half way leaves the old file whole and no temporary file behind
before = open(out, "rb").read()
_fsync = os.fsync


def boom(fd):
    raise OSError(28, "No space left on device")


os.fsync = boom
win.dialogs.message = lambda text, title="": INFO.append((title, text))
ok = win.save_csv(out, "csv")
os.fsync = _fsync
check("SR-39: a failed save says so", ok is False)
check("SR-39: and leaves the old file as it was", open(out, "rb").read() == before)
check("SR-39: with no temporary file left", sorted(os.listdir(tmpd)) == ["comma.csv", "out.csv", "semi.csv", "sep.csv"], os.listdir(tmpd))

print("ERRORS IN CALLBACKS: %d" % len(ERRORS))
for e in ERRORS[:5]:
    print(e)
bad = [n for n, ok in checks if not ok]
print("%d checks, %d failed" % (len(checks), len(bad)))
sys.stdout.flush()
os._exit(1 if bad or ERRORS else 0)
