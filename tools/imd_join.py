#!/usr/bin/env python3
"""Inventory Movement Dashboard: rebuild the single-file page from page code + data files (inverse of imd_split.py).

  python3 imd_join.py <dir with index.html and data/> <full.html>
Use it as the "fresh read" step: list_files + read_file (index.html, data/*.json) from the live artifact into a
folder, join, then run the usual refresh/patch scripts and dashboard_guard.py on the joined file.
"""
import json, os, re, sys

L_START, L_END = "<!-- IMD-LOADER:start -->", "<!-- IMD-LOADER:end -->"
TAG_RUN, TAG_HELD = "<script>", '<script type="text/x-imd">'


def join(page, data):
    a, b = page.find(L_START), page.find(L_END)
    assert a >= 0 and b > a, "no loader: page is not split"
    s = page[:a] + page[b + len(L_END):]
    s = s.replace(TAG_HELD, TAG_RUN)
    for n in re.findall(r'__IMD\["(\w+)"\]', s):
        ph = f'__IMD["{n}"]'
        assert s.count(ph) == 1, f"{n}: placeholder count {s.count(ph)}"
        assert n in data, f"missing data file data/{n}.json"
        s = s.replace(ph, data[n])
    assert "__IMD[" not in s
    return s


def load_dir(d):
    page = open(os.path.join(d, "index.html"), encoding="utf8", newline="").read()
    data = {}
    for n in re.findall(r'__IMD\["(\w+)"\]', page):
        t = open(os.path.join(d, "data", n + ".json"), encoding="utf8", newline="").read()
        json.loads(t)
        data[n] = t
    return page, data


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    page, data = load_dir(sys.argv[1])
    full = join(page, data)
    open(sys.argv[2], "w", encoding="utf8", newline="").write(full)
    print(f"join OK: {len(data)} data files -> {len(full.encode('utf8')) / 1024:.0f} KB single page")
