#!/usr/bin/env python3
"""Turn the ONT exit Truck Execution Board into a generic one-origin template ("exit engine").
The Material Movement Dashboard's Home tab fills it from a dropped Coverage Plan.
Tokens the dashboard replaces: @@TITLE@@ @@EYEBROW@@ @@SUBLINE@@ @@ONAME@@ @@ONAMEF@@ @@TPFX@@
@@PLANLBL@@ @@HOLDTXT@@ @@NSTXT@@ and /*@@DATA@@*/ (all data vars, incl. RL_GEN).
Usage: python3 make_engine.py boards/ont.html lg/engine-exit.html"""
import re, sys

def one(s, old, new):
    n = s.count(old)
    if n != 1:
        sys.exit(f"{n}x: {old[:80]!r}")
    return s.replace(old, new)

def main(src, dst):
    s = open(src, encoding="utf8").read()
    # head
    s = re.sub(r"<title>[^<]*</title>", "<title>@@TITLE@@</title>", s, count=1)
    s = re.sub(r'<meta name="claude:search" content="[^"]*">', '<meta name="claude:search" content="Truck Execution Board: plan trucks for a material move, set pickup days, answer rulings and approve before transfer orders post.">', s, count=1)
    s = one(s, '<div class="eyebrow">ONT exit · Nellson Ontario to Assemblers and UNIS Chicago</div>', '<div class="eyebrow">@@EYEBROW@@</div>')
    s = re.sub(r'<div class="sub">As of Mon 12/7 · ONT Movement Plan[^<]*</div></header>', '<div class="sub">@@SUBLINE@@</div></header>', s, count=1)
    s = one(s, "<label>Transit Ontario to Chicago, calendar days", "<label>Transit, calendar days")
    # data block -> placeholder
    a = s.find('var RUNL="ONT exit"'); b = s.find('var DEFAULTS=', a); b = s.find(';', b) + 1
    assert a > 0 and b > a
    s = s[:a] + "/*@@DATA@@*/" + s[b:]
    # rulings literal -> generated list
    a = s.find("var RL=["); b = s.find("]];\n", a)
    b = s.find("];", s.find('{id:"r5"', a)) + 2
    assert a > 0 and b > a, "RL"
    s = s[:a] + "var RL=RL_GEN;" + s[b:]
    # run-specific code
    s = one(s, 'var dmemo="Network move | ONT exit plan 12/7 | "+t.id+" | Nellson Ontario -> "', 'var dmemo="Network move | @@PLANLBL@@ | "+t.id+" | @@ONAMEF@@ -> "')
    s = one(s, "<h2>Nellson Ontario to Chicago</h2>", "<h2>@@ONAMEF@@ to '+DESTTXT+'</h2>")
    s = one(s, "</span> plan 12/7, Ontario to Chicago</div>", "</span> @@PLANLBL@@</div>")
    s = one(s, "Earliest pickup '+lab(inp(\"earliest\"))+' (assumed). Section B mastercases held.</div>", "Earliest pickup '+lab(inp(\"earliest\"))+' (assumed). @@HOLDTXT@@</div>")
    s = one(s, "<div class=\"hv\">As soon as possible</div>", "<div class=\"hv\">'+esc(REQTXT)+'</div>")
    # EPG card only when the plan has an EPG line
    s = one(s, "   '<div class=\"hk '+(eD?\"ok\":\"warn\")+'\"><div class=\"hl\">EPG-S, 20 totes, ", "   (!LINES.some(function(l){return l.epg;})?'':'<div class=\"hk '+(eD?\"ok\":\"warn\")+'\"><div class=\"hl\">EPG-S, ")
    s = one(s, "<div class=\"hn\">40,000 lb on 20 pallets</div></div>';}", "<div class=\"hn\">'+fmt(LINES.filter(function(l){return l.epg;}).reduce(function(a,l){return a+l.net;},0))+' lb</div></div>');}")
    s = one(s, '"Every line is in NetSuite at Ontario (12/7)."', 'NSTXT')
    s = s.replace('c.dataset.lane==="ONT"', "c.dataset.lane===ORIGIN")
    s = s.replace('origin:"ONT",type:type', "origin:ORIGIN,type:type")
    s = s.replace('data-lane="ONT"', 'data-lane="\'+ORIGIN+\'"')
    s = s.replace('title="Open TOs and POs due in NetSuite 12/7"', 'title="\'+esc(DOCKTXT)+\'"')
    s = s.replace("ONT-CHI-", "@@TPFX@@")
    s = s.replace("Nellson Ontario", "@@ONAMEF@@").replace("Ontario", "@@ONAME@@")
    left = [w for w in ["ONT exit", "12/7", "Ontario", "PT5439", "Sam/Juno"] if w in s]
    print("left literals:", left)
    open(dst, "w", encoding="utf8").write(s)
    print("engine ->", dst, len(s))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
