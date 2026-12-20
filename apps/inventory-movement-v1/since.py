#!/usr/bin/env python3
"""Start date for ns.to_headers: min(today-21, earliest live RULES.runs build - 35 days), so older TOs of an active run
stay in (production-readiness-dashboard SKILL.md step 1; claude.ai runs used 11/10).
  python3 apps/inventory-movement-v1/since.py <base.html> <YYYY-MM-DD>"""
import datetime as dt, re, sys
h = open(sys.argv[1], encoding='utf8').read(); d = dt.date.fromisoformat(sys.argv[2])
i = h.find('const RULES = '); k = h.find('runs:', i); e = h.find('\n  }', k)
builds = [dt.date.fromisoformat(b) for b in re.findall(r"build:'(\d{4}-\d\d-\d\d)'", h[k:e])]
print(min([d - dt.timedelta(days=21)] + [b - dt.timedelta(days=35) for b in builds]).isoformat())
