#!/usr/bin/env python3
"""NetSuite Super Highway: three-way truck check engine.

Joins every open Transfer Order in NetSuite (the record Kat's TO tracker exports) with
  1. Owlery   - daily PO/TO Shipment Report CSV (Gmail, 6am ET, logistics@)
  2. WMS      - UNIS WISE nightly workbook (Paul's Drive folder) + Summit e-Vista
                Daily Inventory History CSV (Gmail, 3am CT)
  3. Broker   - 9am / 3pm broker status emails (source not wired yet -> NA)
  + Documents - packing lists / BOL / POD PDFs found per TO (WISE DN files, partner emails)
and decides, per TO, which IF / IR is due and which packing list must be requested.

Usage:
  python3 build.py --data DIR --asof YYYY-MM-DD --out shw.json
Inputs in DIR (names are globbed, newest wins):
  ns_lines_p*.json        SuiteQL open-TO lines (see SQL in README)
  ns_lines_p1_summary.json optional origin/ship flags for TOs paged out of the lines pull
  ns_docs*.json           SuiteQL IF/IR documents against TOs
  owlery_*.csv            Owlery PO/TO shipment report
  unis_nightly_*.xlsx     UNIS All Nightly Reports (all copies are read; union)
  summit_invhist_*.csv    Summit e-Vista inventory history
  docs.json               optional PDF/document register {TO: [{name,kind,src,url,date}]}
Rules (do not break): NA when a source has no data; never count shipped/received unless
a source shows it; an ETA or open order is risk, not coverage.
"""
import argparse, glob, json, os, re
from datetime import date, datetime, timedelta
import pandas as pd
import numpy as np

OUT_OF_SCOPE = re.compile(r"RealCold|ColdTrack|RoadTex", re.I)   # FG lanes, excluded like the TO Close-Out Tracker
STATUS_NAME = {"B": "Pending fulfillment", "D": "Partially fulfilled", "E": "Pending receipt (partial)", "F": "Pending receipt"}
WMS_SITES = {"UNIS": re.compile(r"^UNIS", re.I), "SUMMIT": re.compile(r"^Summit Cold", re.I)}


def d(s):
    if s is None or (isinstance(s, float) and np.isnan(s)) or str(s).strip() in ("", "nan", "NaT"):
        return None
    s = str(s).strip()
    for f in ("%m/%d/%Y", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%m.%d.%Y"):
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def bdays(a, b):
    """Business days from a to b (Mon-Fri), Chuck's RM Posting Lag convention, floor 0."""
    if not a or not b:
        return None
    return max(0, int(np.busday_count(a, b)))


def site(loc):
    for k, r in WMS_SITES.items():
        if loc and r.search(loc):
            return k
    return None


def load_ns(data):
    rows = []
    for f in sorted(glob.glob(os.path.join(data, "ns_lines_p*.json"))):
        if f.endswith("_summary.json"):
            continue
        rows += json.load(open(f))["data"]
    tos = {}
    for r in rows:
        t = tos.setdefault(r["tranid"], {"to": r["tranid"], "nsId": r["id"], "status": r["status"], "trandate": r["trandate"],
                                         "memo": (r.get("memo") or "").replace("&gt;", ">"), "dest": r["to_loc"], "origin": None,
                                         "items": {}, "shippedQty": 0.0, "receivedQty": 0.0})
        q, sr = float(r["quantity"] or 0), float(r["quantityshiprecv"] or 0)
        it = t["items"].setdefault(r["item_name"], {"ordered": 0.0, "shipped": 0.0, "received": 0.0})
        if q < 0:
            t["origin"] = t["origin"] or r["line_loc"]
            it["shipped"] = max(it["shipped"], sr)
        else:
            it["ordered"] = q
            it["received"] = max(it["received"], sr)
    supp = os.path.join(data, "ns_lines_p1_summary.json")
    extra = json.load(open(supp)) if os.path.exists(supp) else {}
    for t in tos.values():
        t["shippedQty"] = sum(i["shipped"] for i in t["items"].values())
        t["receivedQty"] = sum(i["received"] for i in t["items"].values())
        t["orderedQty"] = sum(i["ordered"] for i in t["items"].values())
        if t["to"] in extra:
            t["origin"] = t["origin"] or extra[t["to"]].get("origin")
    docs = []
    for f in sorted(glob.glob(os.path.join(data, "ns_docs*.json"))):
        docs += json.load(open(f))["data"]
    return tos, docs


def load_owlery(data):
    f = sorted(glob.glob(os.path.join(data, "owlery_*.csv")))[-1]
    df = pd.read_csv(f, dtype=str)
    out = {}
    for _, r in df.iterrows():
        out[str(r["Order Number"]).strip()] = {
            "status": r["Load Status"], "load": r["Load Number"], "type": r["Order Type"], "ref": r.get("Order Reference Numbers"),
            "pu": r["Pickup Location"], "dl": r["Delivery Location"],
            "schedPU": d(r["Scheduled Pickup"]), "actPU": d(r["Actual Pickup"]),
            "schedDL": d(r["Scheduled Delivery"]), "actDL": d(r["Actual Delivery"])}
    return out, os.path.basename(f)


def load_unis(data):
    ship, recv, osr, isr = {}, {}, {}, {}
    files = sorted(glob.glob(os.path.join(data, "unis_nightly_*.xlsx")))
    for f in files:
        x = pd.ExcelFile(f)
        s = x.parse("Daily Shipping Report", dtype=str)
        for _, r in s.iterrows():
            for k in {r.get("ReferenceNo"), r.get("PONo")}:
                if isinstance(k, str):
                    ship[k.strip()] = {"date": d(r.get("ShippedDate")), "dn": r.get("OrderNo"), "file": os.path.basename(f)}
        for sheet in ("MTD Receiving Report", "Daily Receiving Report"):
            s = x.parse(sheet, dtype=str)
            for _, r in s.iterrows():
                for k in {r.get("ReferenceNo"), r.get("PONo")}:
                    if isinstance(k, str):
                        recv[k.strip()] = {"date": d(r.get("ReceivedDate")), "rn": r.get("ReceiptNo"), "file": os.path.basename(f)}
        s = x.parse("Outbound Schedule Report", dtype=str)
        for _, r in s.iterrows():
            k = r.get("ReferenceNo")
            if isinstance(k, str):
                osr[k.strip()] = {"status": r.get("Status"), "dn": r.get("OrderNo"), "appt": d(r.get("AppointmentDate"))}
        s = x.parse("Inbound Schedule Report", dtype=str)
        for _, r in s.iterrows():
            k = r.get("ReferenceNo")
            if isinstance(k, str):
                isr[k.strip()] = {"status": r.get("Status"), "rn": r.get("ReceiptNo"), "appt": d(r.get("AppointmentDate"))}
    return ship, recv, osr, isr, [os.path.basename(f) for f in files]


def load_summit(data):
    files = sorted(glob.glob(os.path.join(data, "summit_invhist_*.csv")))
    if not files:
        return {}, {}, None
    df = pd.read_csv(files[-1], dtype=str, index_col=False)
    ship, recv = {}, {}
    for _, r in df.iterrows():
        tt = str(r.get("TRANSACTION TYPE") or "")
        if not (tt.startswith("Shipped") or tt.startswith("Received")):
            continue
        refs = " ".join(str(r.get(c) or "") for c in ("REFERENCE 1", "REFERENCE 2"))
        for to in set(re.findall(r"TO\d{4,8}", refs.replace(" ", ""))):
            rec = {"date": d(str(r.get("TRANSACTION EFFECTIVE DATE")).strip()), "doc": r.get("DOCUMENT NUMBER"), "file": os.path.basename(files[-1]),
                   "who": r.get("CONSIGNEE/SHIPPER/OTHER")}
            (ship if tt.startswith("Shipped") else recv)[to] = rec
    return ship, recv, os.path.basename(files[-1])


LOCS = [(r"^UNIS", "UNIS"), (r"Assemblers", "ASMB"), (r"Summit Cold", "Summit"), (r"Bolke Miller|BMC", "BMC"),
        (r"Nellson - Ontario|Nellson ONT", "Nellson ONT"), (r"Nellson - Anjou|Multibar", "Nellson ANJ"), (r"Tandem", "Tandem"),
        (r"Long Grove|LONG GROVE", "Long Grove"), (r"First Logistics", "FL"), (r"Turkey Hill", "Turkey Hill"), (r"Hershey", "Hershey"),
        (r"Idaho Milk", "Idaho Milk"), (r"^DSW", "DSW"), (r"Georgia Nut|GEORGIA NUT", "Georgia Nut"), (r"Barchemy", "Barchemy"),
        (r"Core X", "Core X"), (r"Denali", "Denali"), (r"Envision", "Envision"), (r"Mountaintop", "Mountaintop"), (r"Murphy", "Murphy"),
        (r"Keystone", "Keystone"), (r"RealCold", "RealCold"), (r"ColdTrack", "ColdTrack"), (r"RoadTex|Roadtex", "RoadTex")]


def loc(s):
    s = str(s or "").strip()
    for r, v in LOCS:
        if re.search(r, s, re.I):
            return v
    return s or "Unknown"


REAL_TO = re.compile(r"TO\d{4,8}")            # real transfer orders only
EXCLUDE = re.compile(r"RealCold|ColdTrack", re.I)   # Derek, 12/4: these lanes are out entirely
WINDOW_DAYS = 30                 # Derek: last 30 days + all future TOs
NO_OUTBOUND = {"Turkey Hill"}   # Derek tracks Turkey Hill inbound paperwork only
DROP_ORIGIN = {"Hershey"}
DROP_LOC = {"Core X", "FL"}     # Derek, 12/4: Core X and First Logistics removed from the board (either side of the lane)       # Derek, 12/4: Hershey outbound TOs are removed from the board entirely

# required paperwork per leg: kind on file -> slot it fills
SLOTS = {"out": [("BOL", ("BOL", "Signed TO")), ("Packing list", ("Packing list",))],
         "in": [("Receipt", ("Receipt", "POD"))]}


def docsets(rows, delivered, reg, owl, u_ship, u_recv, s_ship, s_recv, today):
    """Document completeness per TO that moved: BOL + packing list for the outbound leg, receipt/POD for the inbound leg.
    Due date = when the inventory moved in the origin's / destination's WMS; Owlery actuals when no WMS feed."""
    seen, out = set(), []
    byto = {r["to"]: r for r in rows}
    cands = [(r["to"], r["origin"], r["dest"], bool(r["pu"]) or bool(r["dl"]), bool(r["dl"]), r.get("nsId"), r["scope"], False) for r in rows if r["pu"] or r["dl"]]
    cands += [(x["order"], x["pu"], x["dl"], True, True, None, x["scope"], True) for x in delivered if x["type"] == "TO" and x["order"] not in byto]
    for to, o, dst, moved_out, moved_in, nsid, scope, closed in cands:
        if to in seen:
            continue
        seen.add(to)
        ow, r = owl.get(to), byto.get(to)
        ol, dl_ = loc(o), loc(dst)
        legs = {}
        if moved_out and ol not in NO_OUTBOUND:
            fd, fs = None, None
            if ol == "UNIS" and to in u_ship: fd, fs = u_ship[to]["date"], "UNIS WMS shipped"
            elif ol == "Summit" and to in s_ship: fd, fs = s_ship[to]["date"], "Summit WMS shipped"
            elif ow and ow["actPU"]: fd, fs = ow["actPU"], "Owlery picked up"
            elif r:
                dd = sorted(x for x in (d(e.get("date")) for e in r["pu"]) if x)
                if dd: fd, fs = dd[0], r["pu"][0]["src"]
            legs["out"] = (ol, fd, fs)
        if moved_in:
            fd, fs = None, None
            if dl_ == "UNIS" and to in u_recv: fd, fs = u_recv[to]["date"], "UNIS WMS received"
            elif dl_ == "Summit" and to in s_recv: fd, fs = s_recv[to]["date"], "Summit WMS received"
            elif ow and ow["actDL"]: fd, fs = ow["actDL"], "Owlery delivered"
            elif r:
                dd = sorted(x for x in (d(e.get("date")) for e in r["dl"]) if x)
                if dd: fd, fs = dd[0], r["dl"][0]["src"]
            legs["in"] = (dl_, fd, fs)
        files = reg.get(to, [])
        # Derek, 12/4: the clock starts when the truck DELIVERS. Each delivered TO needs its packing list
        # (owed by the origin) and its receipt sheet (owed by the destination). BOL is shown, not required.
        if "in" not in legs:
            continue                                   # not delivered yet: shown under Coming up / in transit
        dname, fd, fs = legs["in"]
        slots = []
        # Derek, 12/4: Assemblers' outbound BOL is also its packing list, and any BOL that is not Owlery's
        # auto-generated one (signed scans, partner BOLs, WISE BOLs) is a correct shipping document -> it fills the packing-list slot.
        for slot, kinds, lname, req in (("Packing list", ("Packing list", "BOL / Packing list", "BOL", "Signed TO"), ol, ol not in NO_OUTBOUND),
                                        ("Receipt", ("Receipt", "POD"), dname, True),
                                        ("BOL", ("BOL", "Signed TO", "BOL / Packing list"), ol, False)):
            hit = sorted([x for x in files if x.get("kind") in kinds], key=lambda x: (x.get("kind") not in ("Packing list", "BOL / Packing list"), x.get("date") or "9999"))
            h = hit[0] if hit else None
            dd = d(h.get("date")) if h else None
            # Derek, 12/4: time to document = from the truck LEAVING the origin (packing list / BOL) or ARRIVING at the
            # destination (receipt). Falls back to delivery when no departure date exists.
            sd, ss = (legs["out"][1], legs["out"][2]) if slot != "Receipt" and "out" in legs and legs["out"][1] else (fd, fs)
            slots.append({"slot": slot, "loc": lname, "required": req, "due": str(sd or ""), "dueSrc": ss, "event": "departed" if sd is not fd else "delivered",
                          "have": bool(h), "doc": ({k: h.get(k) for k in ("name", "kind", "src", "date", "url", "drive", "wise", "folder", "evista")} if h else None),
                          "lag": bdays(sd, dd) if (h and sd and dd) else None,
                          "open": None if h or not sd else bdays(sd, today)})
        if not slots:
            continue
        out.append({"to": to, "origin": ol, "dest": dl_, "scope": scope, "delivered": str(fd or ""),
                    "complete": all(x["have"] for x in slots if x["required"]), "slots": slots})
    out.sort(key=lambda x: max((s["due"] for s in x["slots"]), default=""), reverse=True)
    return out


SRC_LINKS = {}


def build(data, asof):
    global SRC_LINKS
    sp = os.path.join(data, "sources.json")
    SRC_LINKS = json.load(open(sp)) if os.path.exists(sp) else {}
    today = d(asof)
    tos, docs = load_ns(data)
    owl, owl_file = load_owlery(data)
    u_ship, u_recv, u_osr, u_isr, u_files = load_unis(data)
    s_ship, s_recv, s_file = load_summit(data)
    reg = json.load(open(os.path.join(data, "docs.json"))) if os.path.exists(os.path.join(data, "docs.json")) else {}
    # doc_matches.json: {drive file id: {to, kind, name, why}} - TO read from the document text itself (OCR / Drive full-text),
    # for files named by RC / LT / carrier numbers or batch scans filed under one TO. Overrides name/subject matching.
    mp = os.path.join(data, "doc_matches.json")
    DOCMATCH = json.load(open(mp)) if os.path.exists(mp) else {}
    # freight@ inbox collector (Apps Script "Super Highway - Freight Docs Index" sheet, exported as CSV)
    fp = os.path.join(data, "freight_index.csv")
    if os.path.exists(fp):
        fi = pd.read_csv(fp, dtype=str).fillna("")
        # Summit e-Vista scans arrive as OR-<document number>; the e-Vista history report maps that number to the TO
        sdoc = {}
        for f in sorted(glob.glob(os.path.join(data, "summit_invhist_*.csv"))):
            sd = pd.read_csv(f, dtype=str, index_col=False).fillna("")
            for _, r in sd.iterrows():
                t = re.findall(r"TO\d{4,8}", (r.get("REFERENCE 1", "") + " " + r.get("REFERENCE 2", "")).replace(" ", ""))
                if t and r.get("DOCUMENT NUMBER"):
                    sdoc[str(r["DOCUMENT NUMBER"]).strip()] = t[0]
        # loads Owlery names without a TO number: map "PO # 148114", "LT4951-1", "TO-LT4816", load names, to the Owlery order
        norm = lambda v: re.sub(r"[\s#]", "", str(v).upper())
        refmap, ltcount = {}, {}
        for num, ow in owl.items():
            if ow["type"] != "TO":
                continue
            toks = [num] + [r for r in re.split(r"\s*[,/&]\s*", str(ow.get("ref") or "")) if r and r != "nan"]
            for tk in toks:
                refmap.setdefault(norm(tk), num)
            for lt in set(re.findall(r"LT\d{4}(?:-\d+)?", num.upper())):
                ltcount.setdefault(lt, set()).add(num)
        for lt, nums in ltcount.items():
            if len(nums) == 1:
                refmap.setdefault(lt, next(iter(nums)))
        # one file = one TO (same rule as the collector's decide_, applied to rows filed before it existed):
        # TO in the file name wins; a file named with its own PO/LT number does not inherit the subject's TOs;
        # N TOs in the subject + N files in the email -> matched in order (BMC); otherwise ambiguous -> not counted.
        TORX = re.compile(r"\bTO[#:\-]?\s?(\d{4,8})\b")
        REFRX = re.compile(r"\bTO[A-Z]{0,3}\s*-\s*LT\d{4}|\b(?:TH\s*)?PO\s*#?\s*\d{5,7}\b|\bLT\d{4}(?:-\d+)?\b", re.I)
        fi["_idx"] = fi["key"].str.extract(r":(\d+)$")[0].fillna("0").astype(int)
        nfiles = fi.groupby("message_id")["_idx"].nunique().to_dict()
        rank = {}
        for mid, g in fi.groupby("message_id"):
            for k, ix in enumerate(sorted(g["_idx"].unique())):
                rank[(mid, ix)] = k
        def keep_row(x):
            name, subj0 = x["attachment"], re.sub(r"^((re|fw|fwd):\s*)+", "", x["subject"], flags=re.I)
            nt = ["TO" + n for n in TORX.findall(name)]
            if nt:
                return x["to"] in nt, "name"
            if REFRX.search(name):
                return False, "ref"
            st = list(dict.fromkeys("TO" + n for n in TORX.findall(subj0)))
            if len(st) <= 1:
                return True, "subject"
            if nfiles.get(x["message_id"]) == len(st):
                return x["to"] == st[rank[(x["message_id"], x["_idx"])]], "position"
            return False, "multi"
        for _, x in fi.iterrows():
            to, kind = x["to"].strip().upper(), x["kind"].strip()
            ref = x.get("ref", "")
            fm = re.search(r"/d/([^/?]+)", x["drive_url"])
            if fm and fm.group(1) in DOCMATCH:            # document text says which TO (OCR / Drive full-text): wins over name rules
                continue                                  # added below from doc_matches.json
            if to:
                ok, how = keep_row(x)
                if not ok:
                    continue
            if not to and ref and not re.match(r"(OR|IR|RC)-?\d", ref):
                for tk in re.split(r"\s+(?=TO|TH|PO|LT|TL|LTL|REUP)", ref):
                    if norm(tk) in refmap:
                        to = refmap[norm(tk)]
                        break
            snd, subj = x["sender"].lower(), x["subject"]
            # same rules as the collector's decide_(), so rows filed before reclassify() are read correctly
            owl_thread = re.search(r"details and documents for (pickup|dropoff)", subj, re.I)
            if snd.endswith("owlery.ai") or re.match(r"(bol|packing list) - ", x["attachment"], re.I):
                continue                                  # Owlery-generated BOL / packing list: unsigned, not proof
            if re.search(r"ship order", x["attachment"], re.I):
                kind = "Packing list"                     # ASMB packing list ("Ship Order #######.pdf")
            elif owl_thread and re.match(r"(re|fw|fwd):", subj, re.I) and kind in ("Unknown", ""):
                kind = "POD" if owl_thread.group(1).lower() == "dropoff" else "BOL"
            if snd.endswith("tandemfoods.com") and kind in ("Unknown", ""):
                kind = "Receipt"
                tt = re.findall(r"TO\d{4,8}", x["attachment"])
                if tt and to not in tt:
                    continue                              # file belongs to the TO in its own name only
            if snd.endswith("summitcold.com") and re.match(r"attached image", subj, re.I):
                ref = ref or (re.findall(r"(?:OR|RC)-?\d+", x["attachment"]) or [""])[0]
                kind = "Receipt" if re.match(r"RC", x["attachment"], re.I) else "BOL"   # RC- = Summit receiving receipt, OR- = shipping order
            if not to and ref:
                to = sdoc.get(re.sub(r"\D", "", ref), "")
            if not re.fullmatch(r"TO\d{4,8}", to) or kind not in ("BOL", "BOL / Packing list", "Packing list", "Receipt", "POD", "Commercial invoice"):
                continue
            if any(y.get("drive") == x["drive_url"] for y in reg.get(to, [])):
                continue
            reg.setdefault(to, []).append({"name": x["attachment"], "kind": kind, "src": "Freight inbox · " + x["partner"],
                                           "date": x["email_date"][:10], "url": x["gmail_url"], "drive": x["drive_url"],
                                           "folder": x.get("to_folder", "") if str(x.get("to_folder", "")).startswith("http") else ""})
    fid_of = lambda u: (re.search(r"/d/([^/?]+)", u or "") or [None, None])[1]
    if DOCMATCH:
        fimap = {}
        if os.path.exists(fp):
            for _, x in fi.iterrows():
                fimap.setdefault(fid_of(x["drive_url"]), x)
        for t in list(reg):                               # drop a matched file from every TO it does not belong to
            reg[t] = [y for y in reg[t] if not (fid_of(y.get("drive")) in DOCMATCH and DOCMATCH[fid_of(y.get("drive"))]["to"] != t)]
        for fid, mt in DOCMATCH.items():
            to = mt["to"]
            if any(fid_of(y.get("drive")) == fid for y in reg.get(to, [])):
                for y in reg[to]:
                    if fid_of(y.get("drive")) == fid:
                        y["kind"] = mt["kind"]
                continue
            x = fimap.get(fid)
            reg.setdefault(to, []).append({"name": mt.get("name") or (x["attachment"] if x is not None else fid), "kind": mt["kind"],
                                           "src": "Freight inbox · matched by document text" if x is not None else "Drive · matched by document text",
                                           "date": (x["email_date"][:10] if x is not None else ""), "url": (x["gmail_url"] if x is not None else ""),
                                           "drive": "https://drive.google.com/file/d/%s/view" % fid, "folder": "", "matchWhy": mt.get("why", "")})

    # IF / IR documents by TO
    ifir = {}
    for x in docs:
        m = re.search(r"#(\S+)$", x["from_to"] or "")
        if not m:
            continue
        e = ifir.setdefault(m.group(1), {"IF": [], "IR": []})
        e["IF" if x["type"] == "ItemShip" else "IR"].append({"id": x["tranid"], "date": str(d(x["trandate"])), "created": str(d(x["createddate"]))})

    rows = []
    for t in tos.values():
        to, o, dst = t["to"], t["origin"] or "", t["dest"] or ""
        ow = owl.get(to)
        osite, dsite = site(o), site(dst)
        ev_pu, ev_dl, notes = [], [], []
        # Owlery
        if ow:
            if ow["actPU"] or ow["status"] in ("InProgress", "Delivered", "Invoiced"):
                ev_pu.append({"src": "Owlery", "date": str(ow["actPU"] or ""), "txt": f"{ow['status']}" + (f", picked up {ow['actPU']:%m/%d}" if ow["actPU"] else "")})
            if ow["actDL"] or ow["status"] in ("Delivered", "Invoiced"):
                ev_dl.append({"src": "Owlery", "date": str(ow["actDL"] or ""), "txt": f"{ow['status']}" + (f", delivered {ow['actDL']:%m/%d}" if ow["actDL"] else "")})
        # WMS origin / destination
        wms_out = wms_in = None
        if osite == "UNIS":
            if to in u_ship:
                wms_out = {"src": "UNIS WISE", "date": str(u_ship[to]["date"] or ""), "txt": f"Shipped {u_ship[to]['date']:%m/%d} ({u_ship[to]['dn']})"}
            elif to in u_osr:
                notes.append(f"UNIS outbound {u_osr[to]['status']}" + (f", appt {u_osr[to]['appt']:%m/%d}" if u_osr[to]["appt"] else ""))
        if osite == "SUMMIT" and to in s_ship:
            wms_out = {"src": "Summit e-Vista", "date": str(s_ship[to]["date"] or ""), "txt": f"Shipped {s_ship[to]['date']:%m/%d} (doc {s_ship[to]['doc']})"}
        if dsite == "UNIS":
            if to in u_recv:
                wms_in = {"src": "UNIS WISE", "date": str(u_recv[to]["date"] or ""), "txt": f"Received {u_recv[to]['date']:%m/%d} ({u_recv[to]['rn']})"}
            elif to in u_isr:
                notes.append(f"UNIS inbound {u_isr[to]['status']}" + (f", appt {u_isr[to]['appt']:%m/%d}" if u_isr[to]["appt"] else ""))
        if dsite == "SUMMIT" and to in s_recv:
            wms_in = {"src": "Summit e-Vista", "date": str(s_recv[to]["date"] or ""), "txt": f"Received {s_recv[to]['date']:%m/%d} (doc {s_recv[to]['doc']})"}
        if wms_out:
            ev_pu.append(wms_out)
        if wms_in:
            ev_dl.append(wms_in)
        # documents (PDFs)
        dl_docs = reg.get(to, [])
        have_in_doc = have_out_doc = False
        for x in dl_docs:
            k = x.get("kind")
            if k in ("POD", "Receipt"):
                have_in_doc = True
                if not any(e["src"] == x.get("src") for e in ev_dl):
                    ev_dl.append({"src": x.get("src", k), "date": x.get("date", ""), "txt": x.get("name")})
            if k in ("BOL", "Packing list", "Signed TO", "POD"):
                have_out_doc = True
                if not any(e["src"] == x.get("src") for e in ev_pu):
                    ev_pu.append({"src": x.get("src", "Doc"), "date": x.get("date", ""), "txt": x.get("name")})
        # NetSuite
        ns_if = ifir.get(to, {}).get("IF", [])
        ns_ir = ifir.get(to, {}).get("IR", [])
        shipped = t["shippedQty"] > 0 or bool(ns_if) or t["status"] in ("D", "E", "F")
        received = t["receivedQty"] > 0 or bool(ns_ir)
        full_recv = received and t["orderedQty"] and t["receivedQty"] >= t["orderedQty"] * 0.999

        state, action, need_doc, conf = "On track", None, None, None
        sched_dl = ow["schedDL"] if ow else None
        sched_pu = ow["schedPU"] if ow else None
        if ev_dl and not full_recv:
            if received:
                state, action = "Delivered, IR partial", "Finish the IR (receive the rest or close short)"
            else:
                state = "Delivered, no IR" if shipped else "Delivered, no IF or IR"
                action = "Post IR" if shipped else "Post IF and IR"
            need_doc = None if wms_in or have_in_doc else ("Receiving report from " + dst)
            if not shipped and not wms_out and not have_out_doc:
                need_doc = (need_doc + " + " if need_doc else "") + "outbound packing list from " + o
            conf = len({e["src"] for e in ev_dl})
        elif ev_pu and not shipped:
            state, action = "Picked up, no IF", "Post IF"
            need_doc = None if wms_out or have_out_doc else ("Outbound packing list from " + o)
            conf = len({e["src"] for e in ev_pu})
        elif shipped and not received and sched_dl and sched_dl < today - timedelta(days=1):
            state, action, conf = "Overdue, silent", "Chase broker / Owlery for delivery", 0
        elif not shipped and not ev_pu and sched_pu and sched_pu < today - timedelta(days=1) and ow and ow["status"] in ("Open", "Dispatched", "Ordered"):
            state, action, conf = "Pickup overdue, silent", "Confirm pickup with broker", 0
        elif not ow:
            state = "Not booked" if not shipped else "In transit, no Owlery load"
        elif shipped and not received:
            state = "In transit"
        conflict = None
        if ow and wms_out and ow["status"] in ("Open", "Dispatched", "Ordered"):
            conflict = f"{wms_out['src']} shows shipped, Owlery still {ow['status']}"
        if ow and wms_in and ow["status"] in ("Open", "Dispatched", "Ordered", "InProgress"):
            conflict = f"{wms_in['src']} shows received, Owlery still {ow['status']}"
        if conflict and state in ("On track", "In transit", "Not booked"):
            state, action = "Conflict", "Log to Owlery data issues; hold IF/IR until sources agree"

        age = None
        if state.startswith("Delivered"):
            dd = [d(e["date"]) for e in ev_dl if e.get("date")]
            dd = [x for x in dd if x]
            age = bdays(min(dd), today) if dd else None
        elif state == "Picked up, no IF":
            dd = [d(e["date"]) for e in ev_pu if e.get("date")]
            dd = [x for x in dd if x]
            age = bdays(min(dd), today) if dd else None

        # paperwork slots: what supports the IF (outbound) and the IR (inbound), with links
        srcmap = SRC_LINKS
        out_docs = [x for x in dl_docs if x.get("kind") in ("BOL", "Packing list", "Signed TO", "Commercial invoice")]
        in_docs = [x for x in dl_docs if x.get("kind") in ("Receipt", "POD")]
        if osite == "UNIS" and to in u_ship:
            out_docs.append({"name": f"UNIS shipping report {u_ship[to]['dn']}", "kind": "WMS shipping report", "src": "UNIS nightly", "date": str(u_ship[to]["date"] or ""), "url": srcmap.get(u_ship[to]["file"])})
        if osite == "SUMMIT" and to in s_ship:
            out_docs.append({"name": f"Summit shipment doc {s_ship[to]['doc']}", "kind": "WMS shipping report", "src": "Summit e-Vista", "date": str(s_ship[to]["date"] or ""), "url": srcmap.get(s_ship[to]["file"])})
        if dsite == "UNIS" and to in u_recv:
            in_docs.append({"name": f"UNIS receiving report {u_recv[to]['rn']}", "kind": "WMS receiving report", "src": "UNIS nightly", "date": str(u_recv[to]["date"] or ""), "url": srcmap.get(u_recv[to]["file"])})
        if dsite == "SUMMIT" and to in s_recv:
            in_docs.append({"name": f"Summit receipt doc {s_recv[to]['doc']}", "kind": "WMS receiving report", "src": "Summit e-Vista", "date": str(s_recv[to]["date"] or ""), "url": srcmap.get(s_recv[to]["file"])})
        need_if = not shipped and (bool(ev_pu) or bool(ev_dl))
        need_ir = bool(ev_dl) and not full_recv
        ready = None
        if need_if or need_ir:
            ready = (not need_if or bool(out_docs)) and (not need_ir or bool(in_docs))
        rows.append({
            "to": to, "nsId": t["nsId"], "ns": t["status"], "nsName": STATUS_NAME.get(t["status"], t["status"]),
            "created": str(d(t["trandate"])), "memo": t["memo"][:160], "origin": o, "dest": dst,
            "scope": not bool(OUT_OF_SCOPE.search(o + " " + dst)),
            "owl": ({k: (str(v) if isinstance(v, date) else v) for k, v in ow.items()} if ow else None),
            "pu": ev_pu, "dl": ev_dl, "notes": notes, "conflict": conflict,
            "nsIF": ns_if, "nsIR": ns_ir, "shipped": shipped, "received": received,
            "qty": {"ordered": round(t["orderedQty"], 2), "shipped": round(t["shippedQty"], 2), "received": round(t["receivedQty"], 2)},
            "items": [{"name": k.replace(" (Parent)", ""), **{a: round(b, 2) for a, b in v.items()}} for k, v in t["items"].items()],
            "state": state, "action": action, "needDoc": need_doc, "conf": conf, "age": age,
            "docs": dl_docs, "wmsSite": {"origin": osite, "dest": dsite},
            "outDocs": out_docs, "inDocs": in_docs, "needIF": need_if, "needIR": need_ir, "ready": ready,
        })

    # close-out lag KPI (IF/IR created vs movement date, business days), last 30 days of movement
    lag = []
    for x in docs:
        mv, cr = d(x["trandate"]), d(x["createddate"])
        if mv and cr and mv >= today - timedelta(days=30):
            lag.append({"t": "IF" if x["type"] == "ItemShip" else "IR", "mv": str(mv), "lag": bdays(mv, cr), "wk": str(mv - timedelta(days=mv.weekday()))})
    lag = list({(r["t"], r["mv"], r["lag"], i): r for i, r in enumerate(lag)}.values())

    src = {
        "asof": asof,
        "netsuite": {"label": "NetSuite open TOs (status B, D, E, F) since 8/1 + IF/IR docs since 10/15", "rows": len(tos)},
        "owlery": {"label": owl_file, "rows": len(owl)},
        "unis": {"label": ", ".join(u_files)},
        "summit": {"label": s_file},
        "broker": {"label": None, "why": "9am / 3pm broker email source not identified in Gmail yet; confirm sender or label"},
        "docs": {"label": f"{sum(len(v) for v in reg.values())} documents on file"},
    }
    # every load Owlery shows delivered in its window, with NetSuite close-out status
    openset = {t for t in tos}
    delivered = []
    for num, ow in owl.items():
        if ow["status"] not in ("Delivered", "Invoiced") and not ow["actDL"]:
            continue
        rec = {"order": num, "type": ow["type"], "load": ow["load"], "pu": str(ow["pu"]) if isinstance(ow["pu"], str) else "", "dl": str(ow["dl"]) if isinstance(ow["dl"], str) else "",
               "actPU": str(ow["actPU"] or ""), "actDL": str(ow["actDL"] or ""), "status": ow["status"]}
        if ow["type"] == "TO":
            e = ifir.get(num, {"IF": [], "IR": []})
            row = next((r for r in rows if r["to"] == num), None)
            if row:
                rec["ns"] = row["state"] if row["state"] not in ("On track",) else "Open in NetSuite"
                rec["closed"] = False
            elif e["IR"]:
                rec["ns"] = "Received in NetSuite"; rec["closed"] = True
            else:
                rec["ns"] = "Closed in NetSuite"; rec["closed"] = True
            rec["IF"] = [x["id"] for x in e["IF"]]; rec["IR"] = [x["id"] for x in e["IR"]]
            rec["scope"] = not bool(OUT_OF_SCOPE.search(str(ow["pu"] or "") + " " + str(ow["dl"] or "")))
        else:
            rec["ns"] = None; rec["closed"] = None; rec["IF"] = []; rec["IR"] = []
            rec["scope"] = True
        delivered.append(rec)
    delivered.sort(key=lambda r: r["actDL"] or "", reverse=True)
    nsfile = sorted(glob.glob(os.path.join(data, "ns_lines_p*.json")))[0]
    ns_asof = datetime.fromtimestamp(os.path.getmtime(nsfile)).strftime("%Y-%m-%d %H:%M UTC")
    dpath = os.path.join(data, "drafts.json")
    drafts = json.load(open(dpath)) if os.path.exists(dpath) else {}
    # WISE files confirmed per DN (signed BOL + packing list served by WISE), not yet filed to Drive
    reg2 = {k: list(v) for k, v in reg.items()}
    wp = os.path.join(data, "wise_files.json")
    WURL = "https://wise.logisticsteam.com/client-portal/#/wms/outbound/Inquiry"
    for w in (json.load(open(wp)) if os.path.exists(wp) else []):
        to = w["to"].split(" - ")[0].strip()
        have = {x.get("kind") for x in reg2.get(to, [])}
        if w.get("wiseBol") and not w["signedBol"] and not have & {"BOL", "Signed TO"}:
            reg2.setdefault(to, []).append({"name": f"WISE BOL {w['bolNo']} ({w['dn']})", "kind": "BOL", "src": "WISE " + w["dn"], "date": w["shipped"], "url": WURL, "wise": True})
            have.add("BOL")
        if w["signedBol"] and not have & {"BOL", "Signed TO"}:
            reg2.setdefault(to, []).append({"name": f"{to}.pdf (signed BOL)", "kind": "Signed TO", "src": "WISE " + w["dn"], "date": w["shipped"], "url": WURL, "wise": True})
        if w["packingList"] and "Packing list" not in have:
            reg2.setdefault(to, []).append({"name": f"{w['dn']}_PackingList.pdf", "kind": "Packing list", "src": "WISE " + w["dn"], "date": w["shipped"], "url": WURL, "wise": True})
    # Summit e-Vista (Derek, 12/4: link, don't copy): receipt sheet = e-File upload RC-#####.pdf on the receipt's
    # time block; packing list = PACKING SLIP PS03 (+ OR-##### scan) on the order's time block. Read in Chrome, saved here.
    ep = os.path.join(data, "evista_docs.json")
    EVURL = "https://evista6.summitcoldstorage.com/evista/jsp/delfour/eVistaStart.jsp"
    for to, lst in (json.load(open(ep)) if os.path.exists(ep) else {}).items():
        for x in lst:
            if not any(y.get("kind") == x["kind"] for y in reg2.get(to, [])):
                reg2.setdefault(to, []).append({"name": x["name"], "kind": x["kind"], "src": "Summit e-Vista " + ("receipt " if x["kind"] == "Receipt" else "order ") + x["ref"],
                                                 "date": x["date"], "url": EVURL, "evista": True})
    # Partner emails found in freight@ that the collector didn't file (Derek 12/4: "grab the asmb ones ... from email").
    # Linked to the Gmail thread; ASMB outbound BOL email and BMC "DAVID OUTBOUND BOL" email (body lists BO#### // TO####) = packing list; BMC "DELIVERY TO BMC TO####" = receipt.
    xp = os.path.join(data, "email_docs.json")
    for to, lst in (json.load(open(xp)) if os.path.exists(xp) else {}).items():
        for x in lst:
            kind = "BOL / Packing list" if x["kind"] == "Packing list" else "Receipt"
            if not any(y.get("kind") == kind for y in reg2.get(to, [])):
                reg2.setdefault(to, []).append({"name": x["name"], "kind": kind, "src": "Partner email (" + x.get("src", "ASMB") + ", unfiled)",
                                                 "date": x["date"], "url": "https://mail.google.com/mail/#all/" + x["thread"], "drive": x.get("drive")})
    # WISE inbound: the receiving tally sheet (with photos) per RN is UNIS's receipt document
    ip = os.path.join(data, "wise_inbound.json")
    for w in (json.load(open(ip)) if os.path.exists(ip) else []):
        if not w["tallySheet"]:
            continue
        for ref in re.split(r"\s*&\s*", w["ref"]):
            keys = [k for k in {t["to"] for t in rows} | {x["order"] for x in delivered} if k == ref or k.startswith("PO# " + ref) or ref in k.split(" / ")]
            for to in (keys or [ref]):
                if not any(x.get("kind") in ("Receipt", "POD") for x in reg2.get(to, [])):
                    reg2.setdefault(to, []).append({"name": f"WISE tally sheet {w['rn']}", "kind": "Receipt", "src": "WISE " + w["rn"],
                                                     "date": "", "url": "https://wise.logisticsteam.com/client-portal/#/wms/inbound/Inquiry", "wise": True})
    # SCOPE: last 30 days + everything still to come. A TO stays in view when anything on it (created date,
    # Owlery scheduled/actual pickup or delivery, WMS or document dates) falls on or after today - 30 days.
    cutoff = today - timedelta(days=WINDOW_DAYS)
    def recent(r):
        ds = [d(r["created"])] + [d(e.get("date")) for e in r["pu"] + r["dl"]]
        if r["owl"]:
            ds += [d(r["owl"].get(k)) for k in ("schedPU", "actPU", "schedDL", "actDL")]
        return any(x and x >= cutoff for x in ds)
    rows = [r for r in rows if recent(r)]
    delivered = [x for x in delivered if not x["actDL"] or d(x["actDL"]) >= cutoff]
    dsets = docsets(rows, delivered, reg2, owl, u_ship, u_recv, s_ship, s_recv, today)
    for t in dsets:
        t["slots"] = [x for x in t["slots"] if not x["due"] or d(x["due"]) >= cutoff]
    dsets = [t for t in dsets if t["slots"]]
    # booked TOs that have not moved yet: paperwork not due, shown so nothing is a surprise
    moved = {t["to"] for t in dsets}
    upcoming = []
    for num, ow in owl.items():
        if ow["type"] != "TO" or num in moved or ow["actDL"] or ow["status"] in ("Delivered", "Invoiced"):
            continue
        if ow["schedPU"] and ow["schedPU"] < cutoff:
            continue
        pu, dl = str(ow["pu"]) if isinstance(ow["pu"], str) else "", str(ow["dl"]) if isinstance(ow["dl"], str) else ""
        upcoming.append({"to": num, "origin": loc(pu), "dest": loc(dl), "status": ow["status"], "load": ow["load"],
                         "schedPU": str(ow["schedPU"] or ""), "schedDL": str(ow["schedDL"] or ""),
                         "scope": not bool(OUT_OF_SCOPE.search(pu + " " + dl)),
                         "inTransit": bool(ow["actPU"]) or ow["status"] == "InProgress",
                         "need": (["Packing list"] if loc(pu) not in NO_OUTBOUND else []) + ["Receipt"]})
    upcoming = [u for u in upcoming if REAL_TO.fullmatch(u["to"]) and not EXCLUDE.search(u["origin"] + " " + u["dest"]) and u["origin"] not in DROP_ORIGIN and not {u["origin"], u["dest"]} & DROP_LOC]
    upcoming.sort(key=lambda u: u["schedPU"] or "9999")
    # Derek, 12/4: real transfer orders only (TO + digits; Owlery PO/LT/PS/tanker loads typed as TO are out),
    # delivered on a known date inside the window, and no RealCold or ColdTrack lanes at all.
    dsets = [t for t in dsets if REAL_TO.fullmatch(t["to"]) and t["delivered"] and d(t["delivered"]) >= cutoff
             and not EXCLUDE.search(t["origin"] + " " + t["dest"]) and t["origin"] not in DROP_ORIGIN and not {t["origin"], t["dest"]} & DROP_LOC]
    for t in dsets:
        t["scope"] = not re.search(r"RoadTex", t["origin"] + " " + t["dest"], re.I)
        t["complete"] = all(x["have"] for x in t["slots"] if x["required"])
    return {"asof": asof, "rows": rows, "docsets": dsets, "upcoming": upcoming, "windowDays": WINDOW_DAYS,
            "folders": {"Freight inbox TO folders": "https://drive.google.com/drive/folders/1EaAcr3hmLj175AVVBCQ1ZytuxPrZDB14",
                        "WISE": "https://drive.google.com/drive/folders/1h58TIwGYLB4MdzhkbFKK7UUp3i6rc1W8",
                        "Summit e-Vista": "https://drive.google.com/drive/folders/13ik0EHk-ziQbREOzDSE-DDB-TvT-T1pF",
                        "All packing lists": "https://drive.google.com/drive/folders/1trJKkUGGrUB5-GFCzCkfMFe4pdnxWRlo"}, "lag": lag, "src": src, "drafts": drafts, "delivered": delivered, "nsAsof": ns_asof,
            "driveFolder": "https://drive.google.com/drive/folders/1trJKkUGGrUB5-GFCzCkfMFe4pdnxWRlo",
            "docLog": "https://docs.google.com/spreadsheets/d/1aROyCtWwilBMZ959XRrz6d3RKizxi2IIWe3PZVkejpw/edit"}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--asof", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = build(a.data, a.asof)
    def clean(o):  # NaN/inf from pandas are not valid JSON (the browser's JSON.parse rejects them)
        if isinstance(o, float) and (o != o or o in (float("inf"), float("-inf"))):
            return None
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, list):
            return [clean(v) for v in o]
        return o
    op = os.path.join(a.data, "outreach.json")   # Derek 12/7: per-site contacts + the one open request thread per site
    res["outreach"] = json.load(open(op)) if os.path.exists(op) else {}
    res["siteCodes"] = {"ASMB": "ASMB", "BMC": "BMC", "Summit": "SUMMIT", "UNIS": "UNIS", "Tandem": "TANDEM", "Barchemy": "BARCHEMY", "Long Grove": "LONGGROVE",
                        "Nellson ONT": "NELLSON-ONT", "Nellson ANJ": "NELLSON-ANJ", "DSW": "DSW", "Envision": "ENVISION", "Bridgetown (TN)": "BRIDGETOWN",
                        "SANY": "SANY", "Idaho Milk": "IDAHOMILK", "Mountaintop": "MTB"}
    json.dump(clean(res), open(a.out, "w"), default=str, allow_nan=False)
    # wanted.csv: TOs with a missing BOL / packing list / receipt in the last 45 days -> upload to the freight Drive folder
    asof_d = d(a.asof)
    wanted = sorted({t["to"] for t in res["docsets"] if t["to"].startswith("TO") and any(
        x.get("required", True) and not x["have"] and x["due"] and (asof_d - d(x["due"])).days <= WINDOW_DAYS for x in t["slots"])})
    open(os.path.join(os.path.dirname(os.path.abspath(a.out)), "wanted.csv"), "w").write("\n".join(wanted) + "\n")
    # wanted_detail.csv: one row per missing required document -> read by SuperHighwayActions.gs remind() (the action layer)
    CODE = {"ASMB": "ASMB", "BMC": "BMC", "Summit": "SUMMIT", "UNIS": "UNIS", "Tandem": "TANDEM", "Barchemy": "BARCHEMY", "Long Grove": "LONGGROVE",
            "Nellson ONT": "NELLSON-ONT", "Nellson ANJ": "NELLSON-ANJ", "DSW": "DSW", "Envision": "ENVISION", "Bridgetown (TN)": "BRIDGETOWN",
            "SANY": "SANY", "Idaho Milk": "IDAHOMILK", "Mountaintop": "MTB"}
    import csv
    with open(os.path.join(os.path.dirname(os.path.abspath(a.out)), "wanted_detail.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["to", "doc", "site", "origin", "dest", "moved", "event", "open_bd", "subject_line", "pdf_name"])
        for t in res["docsets"]:
            if not t["scope"]:
                continue
            for x in t["slots"]:
                if x.get("required") and not x["have"] and x["due"] and x["loc"] in CODE and (x.get("open") or 0) >= 1:   # SLA 24 business hours (team 12/18)
                    kind = "PACKING LIST" if x["slot"] == "Packing list" else "RECEIPT"
                    mv = d(x["due"])
                    w.writerow([t["to"], kind, CODE[x["loc"]], t["origin"], t["dest"], x["due"], x.get("event", ""), x["open"],
                                f"DP DOCS | {CODE[x['loc']]}", f"{t['to']}.pdf"])   # v3: one email per site, one PDF per TO
    from collections import Counter
    sc = [r for r in res["rows"] if r["scope"]]
    print("TOs", len(res["rows"]), "in scope", len(sc))
    print(Counter(r["state"] for r in sc))
