#!/usr/bin/env python3
"""Inventory Movement Dashboard: split the single-file page into page code + data files (Derek 12/9).

  python3 imd_split.py <full.html> <outdir> --registry <data/_registry.json from the fresh read>
The registry (Derek 12/9 feed list) is the ONLY list of data feeds. Split refuses to write when:
  - the page holds a data value (JSON, 500+ bytes or with an asof key) that is not in the registry
    ("unregistered feed": add it to the registry, or list it under "code" if it really is page code);
  - a required feed is missing from the page (retire it in the registry first);
  - a retired feed is still in the page.
It copies the registry to <outdir>/data/_registry.json so it is published with the data.
writes <outdir>/index.html (page code + a small loader) and <outdir>/data/<BLOCK>.json for every data block,
plus <outdir>/data/_manifest.json (block names, sha256, build time). imd_join.py is the exact inverse:
join(split(x)) == x byte for byte, so every existing refresh/patch script keeps working on the joined file.

Daily refresh after the merge: fresh read -> imd_join.py -> existing refresh scripts -> imd_split.py ->
publish_files (mode patch) with data/*.json + data/_manifest.json, and index.html ONLY if it differs from the
live one (a data refresh never touches page code). Engine edits: same, and index.html changes.
"""
import hashlib, json, re, sys, time, os

# The feed list lives in data/_registry.json (Derek 12/9), not here. RULES stays in the page code (JS with comments).
FEED_MIN_BYTES = 500  # a JSON value this big (or carrying an asof key) at the top level of the page is data, not code
DECL = re.compile(r"(?:window\.([A-Za-z_$][\w$]*)|(?<![\w$.])(?:const|let|var)\s+([A-Za-z_$][\w$]*))\s*=\s*(?=[\[{\"])")


def load_registry(path):
    reg = json.load(open(path, encoding="utf8"))
    feeds = reg.get("feeds", {})
    for n, f in feeds.items():
        assert re.fullmatch(r"[A-Za-z_]\w*", n), f"registry: bad feed name {n}"
        assert f.get("status") in ("required", "optional", "retired"), f"registry: {n} status must be required, optional or retired"
    return reg


def unregistered(s, reg):
    """Data values in the page that the registry does not know about (name, bytes)."""
    known = set(reg.get("feeds", {})) | set(reg.get("code", {}))
    out, dec = [], json.JSONDecoder()
    for m in DECL.finditer(s):
        n = m.group(1) or m.group(2)
        if n in known or n == "__IMD":
            continue
        try:
            v, e = dec.raw_decode(s[m.end():])
        except ValueError:
            continue
        has_asof = isinstance(v, dict) and any(k in v for k in ("asof", "as_of", "generated", "updated"))
        if e >= FEED_MIN_BYTES or has_asof:
            out.append((n, e))
    return out
TAG_RUN = "<script>"
TAG_HELD = '<script type="text/x-imd">'
L_START, L_END = "<!-- IMD-LOADER:start -->", "<!-- IMD-LOADER:end -->"
PH = '__IMD["{}"]'

LOADER = L_START + r"""<div id="imd-load" style="font:14px Helvetica,Arial,sans-serif;color:#52667d;padding:24px 16px">Loading data…</div><script>
/* Loads the data files, then runs the page scripts in their original order (Derek 12/9 data split). */
(async () => {
  const names = __NAMES__, box = document.getElementById('imd-load');
  const get = async p => { const r = await fetch(p, {cache: 'no-store'}); if (!r.ok) throw new Error(p + ' (' + r.status + ')'); return r.text(); };
  const hex = async t => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)))].map(b => b.toString(16).padStart(2, '0')).join('');
  let man, txt;
  try { [man, ...txt] = await Promise.all(['data/_manifest.json', ...names.map(n => 'data/' + n + '.json')].map(get)); }
  catch (e) { box.style.color = '#c8102e'; box.textContent = 'A data file did not load: ' + e.message + '. Reload the page; if it keeps happening, the last publish was incomplete.'; return; }
  man = JSON.parse(man); const D = {}, off = [];
  for (let i = 0; i < names.length; i++) {
    D[names[i]] = JSON.parse(txt[i]);
    const want = (man.files || {})[names[i]];
    if (want && crypto.subtle && want !== await hex(txt[i])) off.push(names[i]);
  }
  window.__IMD = D;
  if (off.length) { box.style.color = '#c9740a'; box.textContent = 'Heads up: data files ' + off.join(', ') + ' are not from the same refresh as the rest (' + man.build + ').'; } else box.remove();
  for (const old of document.querySelectorAll('script[type="text/x-imd"]')) {
    const s = document.createElement('script'); s.textContent = old.textContent; old.replaceWith(s);
  }
})();
</script>""" + L_END


def real_script_tags(s):
    """Start offsets of real top-level <script> tags (skips '<script>' inside JS strings)."""
    out, i = [], 0
    while True:
        a = s.find(TAG_RUN, i)
        if a < 0:
            return out
        out.append(a)
        b = s.find("</script>", a)
        assert b > 0, "unclosed script"
        i = b + 9


def literal_span(s, name):
    pats = [r"window\." + name + r"\s*=\s*", r"(?<![\w$.])(?:const|let|var)\s+" + name + r"\s*=\s*"]
    hits = []
    for p in pats:
        for m in re.finditer(p, s):
            try:
                _, e = json.JSONDecoder().raw_decode(s[m.end():])
                hits.append((m.end(), m.end() + e))
            except ValueError:
                pass  # e.g. window.UNISFC=keep (code, not data)
    return hits


def feed_problems(s, reg):
    """Everything that breaks the feed list on a joined (single-file) page."""
    bad = [f"unregistered feed {n} ({b} bytes) is still inside the page code: add it to data/_registry.json"
           for n, b in unregistered(s, reg)]
    for n, f in reg.get("feeds", {}).items():
        h = literal_span(s, n)
        if f["status"] == "retired" and h:
            bad.append(f"retired feed {n} is still in the page: take it out of the page code first")
        elif f["status"] == "required" and not h:
            bad.append(f"required feed {n} is missing from the page: mark it retired in data/_registry.json to remove it")
        elif len(h) > 1:
            bad.append(f"feed {n}: expected one data value, found {len(h)}")
    return bad


def split(s, reg):
    for bad in (L_START, TAG_HELD, '__IMD['):
        assert bad not in s, f"input already split or contains reserved text: {bad}"
    probs = feed_problems(s, reg)
    assert not probs, "feed check failed:\n - " + "\n - ".join(probs)
    data, spans = {}, []
    for n, f in reg["feeds"].items():
        if f["status"] == "retired":
            continue
        h = literal_span(s, n)
        if not h:
            continue  # optional and absent
        spans.append((h[0][0], h[0][1], n))
    tags = real_script_tags(s)
    assert len(tags) >= 1
    # rebuild back to front so offsets hold
    edits = [(a, b, PH.format(n)) for a, b, n in spans] + [(t, t + len(TAG_RUN), TAG_HELD) for t in tags]
    for a, b, n in spans:
        data[n] = s[a:b]
    names = [n for _, _, n in sorted(spans)]
    loader = LOADER.replace("__NAMES__", json.dumps(names))
    edits.append((tags[0], tags[0], loader))
    edits.sort(key=lambda x: (x[0], 0 if x[1] == x[0] else 1), reverse=True)
    out = s
    for a, b, rep in edits:
        out = out[:a] + rep + out[b:]
    return out, data, names


def main():
    args = sys.argv[1:]
    if "--registry" not in args or len(args) != 4:
        sys.exit(__doc__)
    i = args.index("--registry")
    regpath = args[i + 1]
    src, outdir = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    reg = load_registry(regpath)
    s = open(src, encoding="utf8", newline="").read()
    try:
        page, data, names = split(s, reg)
    except AssertionError as e:
        sys.exit(f"DO NOT PUBLISH. {e}")
    os.makedirs(os.path.join(outdir, "data"), exist_ok=True)
    regtxt = open(regpath, encoding="utf8", newline="").read()
    open(os.path.join(outdir, "data", "_registry.json"), "w", encoding="utf8", newline="").write(regtxt)
    man = {"build": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "order": names, "files": {}}
    for n, t in data.items():
        open(os.path.join(outdir, "data", n + ".json"), "w", encoding="utf8", newline="").write(t)
        man["files"][n] = hashlib.sha256(t.encode("utf8")).hexdigest()
    json.dump(man, open(os.path.join(outdir, "data", "_manifest.json"), "w"), indent=1)
    open(os.path.join(outdir, "index.html"), "w", encoding="utf8", newline="").write(page)
    # prove it round-trips before anyone publishes it
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from imd_join import join
    assert join(page, data) == s, "round trip failed: do not publish"
    kb = lambda x: f"{len(x.encode('utf8')) / 1024:.0f} KB"
    print(f"Feed check: passed · {len(data)} feeds, 0 unregistered")
    print(f"split OK: page {kb(page)} (was {kb(s)}), {len(data)} data files {kb(''.join(data.values()))}, round trip exact")


if __name__ == "__main__":
    main()
