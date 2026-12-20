#!/usr/bin/env python3
"""Pack / unpack Truck Execution Boards for the Material Movement Dashboard's Logistics tab.

Each board ships as an artifact file x/<file>.json = {"v":1,"iv":b64,"ct":b64}: AES-256-GCM over
gzip(JSON {"v":1,"id","html","seed"}), additional data = the run id. The key and the run list live
only in the dashboard db doc lg/index (rule: read and write need Editor), so a Viewer who fetches
the file gets ciphertext only.

  pack:   python3 lg_pack.py pack --key KEY_B64 --id ont --html board.html [--seed seed.json] --out x/<file>.json
  unpack: python3 lg_pack.py unpack --key KEY_B64 --id ont --in x/<file>.json --out board.html
  newkey: python3 lg_pack.py newkey

seed.json = {"<db path inside the board, e.g. board/state>": {doc}}; the Logistics tab writes it to
db lg/<id>/<path> the first time the board opens if that doc does not exist yet (carries a legacy
board's saved plan and approval across). Leave it out for a new run.
"""
import argparse, base64, gzip, json, os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def b64(b): return base64.b64encode(b).decode()

def pack(key, rid, html, seed):
    payload = json.dumps({"v": 1, "id": rid, "html": html, "seed": seed or {}}, ensure_ascii=False, separators=(',', ':')).encode()
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(payload, 9), rid.encode())
    return {"v": 1, "iv": b64(iv), "ct": b64(ct)}

def unpack(key, rid, obj):
    pt = AESGCM(key).decrypt(base64.b64decode(obj["iv"]), base64.b64decode(obj["ct"]), rid.encode())
    return json.loads(gzip.decompress(pt))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["pack", "unpack", "newkey"])
    ap.add_argument("--key"); ap.add_argument("--id"); ap.add_argument("--html"); ap.add_argument("--seed")
    ap.add_argument("--in", dest="inp"); ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "newkey":
        print(b64(os.urandom(32))); sys.exit()
    key = base64.b64decode(a.key); assert len(key) == 32, "key must be 32 bytes base64"
    if a.cmd == "pack":
        seed = json.load(open(a.seed, encoding="utf8")) if a.seed else {}
        obj = pack(key, a.id, open(a.html, encoding="utf8").read(), seed)
        json.dump(obj, open(a.out, "w"), separators=(',', ':'))
        back = unpack(key, a.id, obj); assert back["html"] == open(a.html, encoding="utf8").read()
        print("packed", a.id, "->", a.out, os.path.getsize(a.out), "bytes")
    else:
        d = unpack(key, a.id, json.load(open(a.inp)))
        open(a.out, "w", encoding="utf8").write(d["html"])
        if d.get("seed"): json.dump(d["seed"], open(a.out + ".seed.json", "w"), indent=1)
        print("unpacked", a.id, "->", a.out)
