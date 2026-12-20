#!/usr/bin/env python3
"""Roll the Inventory Movement Dashboard ENGINE back to a restore point while KEEPING today's data.

  python3 dashboard_restore.py <restore_point index.html> <current live index.html> <out.html>

Takes the page (layout, tabs, filters, every view) from the restore point and copies every DATA block from the
current live page into it, so a revert never loses refreshed NetSuite, Owlery, Geneva, UNIS, docs or plan data.
Data blocks = DATA below (JS object/array literals after `const NAME = `) plus the UMW forecast script and CSS.
A block that is missing from the current page keeps the restore point's copy (reported). Then run
dashboard_guard.py (the restore point's own copy) and the Playwright checks before publishing in patch mode.
"""
import sys

DATA = ["RULES", "NS", "NSASOF", "DOCK", "EXT", "RMLAG", "TRK", "OWLAPI", "GENEVA", "NSD", "BASE", "SNAP",
        "HIST", "PLANNED", "RUNLOG", "MAILEV", "OWNERS", "CAPS", "CLOSED"]
SPANS = [("/* UMWCSS:start */", "/* UMWCSS:end */"), ("<script>/* UMW:start", "/* UMW:end */</script>")]


def literal_end(s, i):
    """i = index of the opening { or [. Returns index just past the matching close. String-aware."""
    op = s[i]
    cl = {"{": "}", "[": "]"}[op]
    depth, j, q = 0, i, None
    while j < len(s):
        c = s[j]
        if q:
            if c == "\\":
                j += 2
                continue
            if c == q:
                q = None
        elif c in "\"'`":
            q = c
        elif c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    raise ValueError("unbalanced literal")


def find_block(s, name):
    for pat in ("const " + name + " = ", "const " + name + "="):
        i = s.find(pat)
        while i >= 0:
            k = i + len(pat)
            while s[k] == " ":
                k += 1
            if s[k] in "{[":
                return k, literal_end(s, k)
            if s[k] in "\"'":
                e = k + 1
                while s[e] != s[k]:
                    e += 2 if s[e] == "\\" else 1
                return k, e + 1
            i = s.find(pat, i + 1)
    return None


def main():
    rp, cur, out = sys.argv[1:4]
    a = open(rp, encoding="utf8").read()
    b = open(cur, encoding="utf8").read()
    done, kept = [], []
    for n in DATA:
        x, y = find_block(a, n), find_block(b, n)
        if not x:
            continue
        if not y:
            kept.append(n)
            continue
        a = a[:x[0]] + b[y[0]:y[1]] + a[x[1]:]
        done.append(n)
    for st, en in SPANS:
        i, j = a.find(st), b.find(st)
        if i < 0 or j < 0:
            kept.append(st)
            continue
        a = a[:i] + b[j:b.find(en, j) + len(en)] + a[a.find(en, i) + len(en):]
        done.append(st.strip("/*<> "))
    open(out, "w", encoding="utf8").write(a)
    print("data copied from current:", ", ".join(done))
    if kept:
        print("kept from restore point (not found in current):", ", ".join(kept))


if __name__ == "__main__":
    main()
