#!/usr/bin/env python3
"""Mandatory step before every publish. Runs the app's guard (apps/apps.json "guard"), and only if it passes writes
state/guard/<app>.json with the sha256 of every file that may be published. The PreToolUse hook
(.claude/hooks/publish_gate_hook.py) refuses any artifact publish whose files do not match a passing record (< 2 h old),
any mode "replace", and any publish_version/edit_version on a registered app (patch mode via publish_files only).

  python3 tools/publish_gate.py <app> <out dir> [--files files.txt] [--remove data/X.json,...]
  python3 tools/publish_gate.py shell apps/shell
Exit 0 = guard passed and recorded; 1 = guard failed (nothing recorded, publish will be blocked).
"""
import hashlib, json, os, subprocess, sys, time, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPS = json.load(open(os.path.join(ROOT, 'apps/apps.json')))['apps']


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def guard_cmd(app, out, a):
    if app == 'shell':
        return [sys.executable, os.path.join(ROOT, 'tools/shell_guard.py'), os.path.join(out, 'index.html')]
    if app in ('inventory-movement-v1', 'inventory-movement-v2', 'warehouse-forecast'):
        g = 'tools/dashboard_guard.py' if app == 'inventory-movement-v2' else 'pre/claude/dashboard_guard.py'  # v1 keeps its own guard
        c = [sys.executable, os.path.join(ROOT, g), os.path.join(out, 'index.html')]
        if '--files' in a: c += ['--files', a[a.index('--files') + 1]]
        if '--remove' in a: c += ['--remove', a[a.index('--remove') + 1]]
        return c
    if app in ('unis-month-view', 'unis-this-week'):
        return [sys.executable, os.path.join(ROOT, 'tools/dataset_guard.py'), out]
    if app == 'closeout-tracker':
        return [sys.executable, os.path.join(ROOT, 'tools/closeout_guard.py'), os.path.join(out, 'index.html')]
    if app == 'super-highway':
        return [sys.executable, os.path.join(ROOT, 'tools/shw_guard.py'), os.path.join(out, 'index.html'), os.path.join(out, 'shw.json')]
    if app == 'work-board':
        return [sys.executable, os.path.join(ROOT, 'tools/shell_guard.py'), '--page', os.path.join(out, 'index.html')]
    raise SystemExit('unknown app ' + app)


def main(a):
    app, out = a[0], a[1]
    if '--files' in a and app.startswith('inventory-movement') and not os.path.exists(a[a.index('--files') + 1]):
        sys.exit('files.txt missing: list_files on the live artifact first')
    r = subprocess.run(guard_cmd(app, out, a), capture_output=True, text=True)
    tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
    print('\n'.join(tail))
    log = os.path.join(ROOT, 'state/guard/guard_log.jsonl')
    os.makedirs(os.path.dirname(log), exist_ok=True)
    files = {os.path.relpath(p, out): sha(p) for p in glob.glob(os.path.join(out, '**', '*'), recursive=True)
             if os.path.isfile(p) and '/work/' not in p + '/' and not p.endswith(('build_report.json', 'files.txt'))}
    rec = {'app': app, 'out': os.path.abspath(out), 'passed': r.returncode == 0, 'at': time.time(), 'tail': tail,
           'files': files, 'slug': APPS.get(app, {}).get('slug')}
    open(log, 'a').write(json.dumps({k: v for k, v in rec.items() if k != 'files'}) + '\n')
    if r.returncode != 0:
        p = os.path.join(ROOT, 'state/guard', app + '.json')
        if os.path.exists(p): os.remove(p)  # a failed guard revokes any earlier pass
        print('GUARD FAILED: do not publish'); sys.exit(1)
    json.dump(rec, open(os.path.join(ROOT, 'state/guard', app + '.json'), 'w'), indent=1)
    print(f'guard passed: {app}, {len(files)} files recorded')


if __name__ == '__main__':
    main(sys.argv[1:])
