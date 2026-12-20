# PRE Ops modules

The page (`apps/ops/index.html`) is the core: one work queue, one centre pane showing an object, one search, filters.
Every feature is a module that adds to that one surface. No tabs, no new pages, no embeds.

A module `<name>` is up to four files, and nothing else may be edited by it:
- `apps/ops/mods/<name>.js`: the browser part. Calls `OPS.register({...})` once.
- `apps/ops/feeds/<name>.py`: optional. `build(ctx) -> {'data': <json>, 'queue': [items], 'sources': {label: asof}}`.
  The build writes `data/<name>.json`; the module reads it with `OPS.feed('<name>')`.
- `apps/ops/checks/<name>.py`: optional, run by the guard. `check(out_dir, data) -> [problems]`. Put parity checks here
  (same numbers as the old page on the same day's data).
- `apps/ops/parity/<name>.md`: which old features this module covers, how each was checked against the old page.

## Build context (`ctx` in a feed)
`date`, `T` (date), `B` (refreshed IMD blocks: NS, NSD, DOCK, TRK, OWLAPI, OWNERS_TBL, EXT, BASE, RUNS), `html` (the
refreshed IMD v1 page text, for any other block), `imd` (out/imd-v1 dir, also has ship_<date>.json), `pull`
(shared/pull.py: `pull.load(id, date)`; only pulls already saved under state/pulls/<date>/), `tos`, `runs`, `sites`,
`people` (the core records, read only), `v2` (dashboards/inventory-movement-v2: page + data/*.json, older as-of), `root`, `out`.
Every block keeps its as-of. Stale data is shown with its date, never passed off as today's.

## Queue item
`{'sev': 0-100, 'kind': 'to'|'run'|'other', 'obj': TO id or run id or key, 'title', 'why', 'act', 'group': 'runs'|'trucks'|'receipts'|'paperwork'|'other', 'go': optional route}`
Sev guide: 85+ run at risk now, 65-84 act today, 50-64 this week, <50 watch. Items for a TO use `kind:'to'` so filters apply.

## Browser API (`window.OPS`)
- `OPS.register({name, init(), sections: {overview|run|to|site|person|settings|<custom type>: arg => ({title, html, order, id})}, after(kind, arg, mainEl), on(act, el, event), queue()})`
  - `sections.X(arg)` returns HTML to append to object X (arg = TO id, run id, site code, person name; null for overview/settings). Lower order = higher on the page (core content is above all sections). Return null to add nothing.
  - Click any element with `data-mod="<name>" data-act="<act>"` → `on(act, el, e)`; change events on `data-mod data-chg` → `on(chg, el, e)`.
  - `queue()` returns extra client-side items (for things that depend on shared state, e.g. a manual override).
- `OPS.addObject(type, {label, keys: () => [...], render: key => html})`: a new kind of object, opened by route `#<type>-<slug(key)>`.
- `OPS.addFilter({id, label, options: [[value, label]], test: (to, value) => bool})`: a select in the top bar applied everywhere.
- `OPS.feed(name)`, `OPS.D` (core data), `OPS.asof`, `OPS.inScope(to)`, `OPS.show(route)`, `OPS.redraw()`, `OPS.current()`.
- Helpers: `OPS.esc`, `OPS.fd` (date), `OPS.n0` (number), `OPS.slug`, `OPS.toLink`, `OPS.runLink`, `OPS.siteLink`, `OPS.personLink`, `OPS.link(route, label)`, `OPS.stTag(status)`, `OPS.SITE`.
- Shared state: `const S = OPS.store('<name>')`; `S.get(key)` → `{v, by, at}` or undefined; `await S.set(key, value)` (null deletes); `S.all()`; `S.on(fn)`; `S.shared()` false means only this browser sees it (say so on screen). `OPS.nameOf(byId)` gives the person's name at render. Never store names.
- CSS classes ready to use: `card`, `grid2`, `scroll`, `stack` (tables that stack on phones), `kpis/kpi`, `tag`, `lk`, `btn`, `btn ghost`, `bars .r .nm .track .v`, `seg`, `legend`, `item`, `note`, `chip`, colours `g s w x`, CSS vars `--royal --sky --good --watch --bad --mute --rule --panel --tint`.

## Rules every module keeps
- Values from data are text: always `OPS.esc()` before joining HTML. Links only if they start with `https://`.
- Nothing counts as shipped or received unless NetSuite shows it (status RC/CL, or an IF/IR doc). Owlery, UNIS, Summit, email signals are "in progress" or queue items.
- Never send email or post anywhere. Drafts are shown with a Copy button.
- Copy logic from the old pages by script where you can (the old code is verified); never retype data.
- Test alone: `python3 apps/ops/build.py --date 2026-12-20 --only <name> --out out/ops-<name> && python3 tools/ops_guard.py out/ops-<name>`.
