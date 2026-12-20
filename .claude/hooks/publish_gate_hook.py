#!/usr/bin/env python3
"""PreToolUse hook: no artifact publish skips the guard. Wired in .claude/settings.json for publish_files,
publish_version, edit_version and db_write. Exit 2 blocks the call (stderr is the reason). Every decision is appended to
state/guard/publish_log.jsonl, which tools/metrics.py counts ("publishes that skipped the guard" must stay 0)."""
import hashlib, json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAX_AGE = 2 * 3600


def done(ok, why, ev):
    ev.update(allowed=ok, why=why, at=time.time())
    os.makedirs(os.path.join(ROOT, 'state/guard'), exist_ok=True)
    open(os.path.join(ROOT, 'state/guard/publish_log.jsonl'), 'a').write(json.dumps(ev) + '\n')
    if not ok:
        print('publish gate: ' + why + ' Run python3 tools/publish_gate.py <app> <out dir> first.', file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


def main():
    h = json.load(sys.stdin)
    tool, ti = h.get('tool_name', ''), h.get('tool_input', {}) or {}
    apps = json.load(open(os.path.join(ROOT, 'apps/apps.json')))['apps']
    by_slug = {a['slug']: k for k, a in apps.items()}
    by_slug.update({a['url'].rsplit('/', 1)[-1]: k for k, a in apps.items()})
    shell = os.path.join(ROOT, 'state/guard/shell.json')
    if os.path.exists(shell):
        s = json.load(open(shell)).get('slug')
        if s: by_slug[s] = 'shell'
    slug = ti.get('slug')
    app = by_slug.get(slug) if slug else None
    ev = {'tool': tool.rsplit('__', 1)[-1], 'slug': slug, 'app': app}
    short = tool.rsplit('__', 1)[-1]
    if short == 'db_write':
        if not app:
            done(True, 'not a registered app', ev)
        rec = _rec(app)
        done(bool(rec), 'dataset write allowed: guard passed' if rec else f'no passing guard record for {app}.', ev)
    if ti.get('mode') == 'replace':
        done(False, 'mode replace is never allowed; publish in patch mode.', ev)
    if short in ('publish_version', 'edit_version') and app:
        done(False, f'{app} publishes in patch mode only (publish_files), never publish_version/edit_version.', ev)
    if short == 'publish_files':
        files = ti.get('files') or []
        if not app and not slug:
            app = 'shell' if any((f.get('path') or '').startswith(os.path.join(ROOT, 'apps/shell')) for f in files) else None
            ev['app'] = app
        if not app:
            done(True, 'not a registered app', ev)
        rec = _rec(app)
        if not rec:
            done(False, f'no passing guard record for {app} in the last 2 hours.', ev)
        for f in files:
            p, as_ = f.get('path'), f.get('as')
            if not p or not os.path.exists(p):
                done(False, f'cannot verify {as_}: path missing.', ev)
            d = hashlib.sha256(open(p, 'rb').read()).hexdigest()
            if rec['files'].get(as_) != d:
                done(False, f'{as_} differs from the guarded build (sha256 mismatch).', ev)
        ev['files'] = [f.get('as') for f in files]
        done(True, 'guard passed and files match', ev)
    done(True, 'not a publish to a registered app', ev)


def _rec(app):
    p = os.path.join(ROOT, 'state/guard', app + '.json')
    if not os.path.exists(p):
        return None
    r = json.load(open(p))
    return r if r.get('passed') and time.time() - r['at'] < MAX_AGE else None


if __name__ == '__main__':
    main()
