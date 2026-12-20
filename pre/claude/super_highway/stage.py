"""stage.py TO KIND SITE DATE BLOBPATH -> copies to pdfs/email, prints upload args (title, parent, sha ref)"""
import sys, json, hashlib, shutil, os
R = '/root/.claude/projects/-home-claude/d945a500-c129-5dea-b404-7b5110016281/tool-results/'
m = json.load(open('data/to_folders.json')); out = []
for line in sys.stdin.read().strip().splitlines():
    to, kind, site, date, blob = line.split('|')
    dst = f'pdfs/email/{to}_{kind.replace(" ","")}_{os.path.basename(blob)}'
    shutil.copy(R + blob if not blob.startswith('/') else blob, dst)
    h = hashlib.sha256(open(dst, 'rb').read()).hexdigest()
    out.append({"to": to, "title": f"{to} - {kind} - {site} - {date}.pdf", "parent": m[to], "ref": f"sha256:{h}:/home/claude/shw/{dst}"})
for o in out: print(json.dumps(o))
