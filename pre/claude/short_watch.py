#!/usr/bin/env python3
"""Short watch (Derek 12/18): past-due short checker + follow-up machine for the POs a truck relies on.

  python3 short_watch.py inputs.json state.json out.json

inputs.json = {
  "today": "YYYY-MM-DD", "signer": "Derek",
  "lines": [{"run","board","truck","pickup","spec","name","qty","uom","po":["LT4988"],"status":"short"|"po","accepted":null|"off"|"on","dest"}],
  "po":   {"LT4988": {"vendor","eta","status","items":[{"item","qty","recv"}]}},      # NetSuite
  "owl":  {"LT4988": [{"load","status","mode","broker","emails":[...],"carrier","pickup_act","drop_act","drop_appt","pickup_plan","facility",
            "thread": {"reply_to": gmail message id, "subject", "to", "cc", "names", "not_ready": true if the latest messages say the shipper is not ready}}]}
}
state.json = {"sent": {"<po>|<kind>": "YYYY-MM-DD"}}   (carried between runs; drafts are not repeated within 1 business day)

Rules
  resolved        NetSuite received the qty the line needs (or the PO is fully received / closed)  -> no email, row drops off
  receiving       Owlery shows the load delivered, NetSuite has not received it 1+ business day later
                  -> UNIS: [UNIS Action Request] RCV-01 draft to the facility group (UNIS SOP); other docks: flag only
  broker_late     PO past its NetSuite ETA (or past the Owlery delivery appointment) and the load is not delivered
                  -> broker email asking for status, new delivery date and the reason
  broker_confirm  PO not yet due, a truck relies on it, and pickup or delivery falls within the next 2 business days
                  -> broker email asking to confirm pickup and the delivery appointment
  no_load         no Owlery load for the PO: past due -> flag for procurement / vendor; due within 3 business days -> flag
Every email is a Gmail DRAFT (Derek sends). Output rows also feed the dashboard "Held up by material" table (EXT.blocked).
"""
import json, sys, datetime as dt

def d(s): return dt.date.fromisoformat(s[:10]) if s else None
def biz_between(a, b):
    """business days from a to b (b after a)."""
    n, x = 0, a
    while x < b:
        x += dt.timedelta(days=1)
        if x.weekday() < 5: n += 1
    return n
def add_biz(a, n):
    x = a
    while n > 0:
        x += dt.timedelta(days=1)
        if x.weekday() < 5: n -= 1
    return x
def md(x): return f"{x.month}/{x.day}" if x else "?"

def pick_emails(load):
    em = load.get("emails") or []
    team = [e for e in em if "team" in e.lower() or e.lower().startswith(("ltl@", "ops@", "dispatch@"))]
    if (load.get("mode") or "").upper() == "LTL":
        team = [e for e in em if e.lower().startswith("ltl@")] + team
    named = [e for e in em if e not in team]
    out = []
    for e in team + named:
        if e not in out: out.append(e)
    return out[:2]

def main(inp, st, outp):
    I = json.load(open(inp)); S = json.load(open(st)) if st else {"sent": {}}
    today = d(I["today"]); signer = I.get("signer", "Derek")
    sent = S.setdefault("sent", {})
    by_po = {}
    for l in I["lines"]:
        for p in l.get("po") or ["(no PO)"]:
            by_po.setdefault(p, []).append(l)
    actions, rows = [], []
    for po, ls in by_po.items():
        P = I["po"].get(po, {}); eta = d(P.get("eta")); loads = I["owl"].get(po, [])
        need = sum(1 for _ in ls)
        specs = ", ".join(sorted({f'{l["spec"]} {l["name"]}' for l in ls}))
        trucks = "; ".join(f'{l["truck"]} ({l["run"]}, pickup {md(d(l.get("pickup")))})' for l in ls)
        first_pick = min([d(l["pickup"]) for l in ls if l.get("pickup")] or [None]) if any(l.get("pickup") for l in ls) else None
        # resolved if every needed item on the PO is received
        items = P.get("items") or []
        want = [it for it in items if any(it["item"].split(" (")[0].lower()[:10] in (l["name"] + " " + l["spec"]).lower() or l["spec"].lower() in it["item"].lower() for l in ls)] or items
        if items and all((it.get("recv") or 0) >= (it.get("qty") or 0) for it in want):
            actions.append({"po": po, "kind": "resolved", "why": "received in NetSuite"}); continue
        past = bool(eta and eta < today)
        delivered = [L for L in loads if L.get("drop_act")]
        moving = [L for L in loads if L.get("pickup_act") and not L.get("drop_act")]
        booked = [L for L in loads if not L.get("pickup_act") and not L.get("drop_act")]
        kind, L, why = None, None, ""
        if delivered:
            L = delivered[-1]; dd = d(L["drop_act"])
            if biz_between(dd, today) >= 1:
                kind = "receiving"; why = f'Owlery: load {L["load"]} ({L.get("broker") or L.get("carrier")}) delivered to {L.get("facility","the dock")} {md(dd)}; NetSuite not received {biz_between(dd, today)} business days later'
        elif moving or booked:
            L = (moving or booked)[0]; appt = d(L.get("drop_appt")); pk = d(L.get("pickup_plan"))
            if past or (appt and appt < today):
                kind = "broker_late"; why = f'PO due {md(eta)}; Owlery load {L["load"]} ({L.get("broker")}) {"in transit" if moving else "not picked up"}, delivery appt {md(appt)}'
            else:
                soon = add_biz(today, 2)
                if (pk and pk <= soon) or (appt and appt <= soon) or (first_pick and first_pick <= add_biz(today, 3)):
                    kind = "broker_confirm"; why = f'PO due {md(eta)}; Owlery load {L["load"]} ({L.get("broker")}) pickup {md(pk)}, delivery appt {md(appt)}'
                else:
                    why = f'on track: Owlery load {L["load"]} ({L.get("broker")}) pickup {md(pk)}, delivery appt {md(appt)}'
        else:
            if past or (eta and eta <= add_biz(today, 3)):
                kind = "no_load"; why = f'PO due {md(eta)} and no Owlery load booked'
            else:
                why = f'PO due {md(eta)}; no load booked yet'
        row = {"id": trucks, "run": ", ".join(sorted({l["run"] for l in ls})), "mat": specs,
               "why": (("PAST DUE. " if past else "") + why).strip(), "po": f'{po} {P.get("vendor","")}'.strip(), "kind": kind or "watch"}
        rows.append(row)
        if not kind: actions.append({"po": po, "kind": "watch", "why": why}); continue
        key = f"{po}|{kind}"; last = d(sent.get(key))
        if last and biz_between(last, today) < 1:
            actions.append({"po": po, "kind": kind, "why": why, "skipped": f"draft already made {md(last)}"}); continue
        email = None
        if kind == "receiving" and "UNIS" in (L.get("facility") or "").upper():
            blocks = first_pick and biz_between(today, first_pick) <= 1
            tier = "A" if blocks else "C"
            body = (f"Hi UNIS team,\n\nPO {po} from {P.get('vendor','the vendor')} was delivered to UNIS Joliet on {md(d(L['drop_act']))} "
                    f"({L.get('carrier') or L.get('broker')}, load {L['load']}), but it still shows as not received in NetSuite. "
                    f"Please prioritize receiving it under its RN; the material ships out on {trucks}.\n\n"
                    f"Code: RCV-01 (Tier {tier})\nReferences: PO {po}, Owlery load {L['load']}\nItem: {specs}\n"
                    f"Requested outcome: receive PO {po} in WISE so it flows to NetSuite\n"
                    f"Blocks shipment: {'yes, pickup ' + md(first_pick) if first_pick else 'no'}\n\n"
                    "Please acknowledge within 2 business hours with an owner and an ETA, and reply in the SOP format: Found, Fix by ETA, Root cause, Prevention.\n\n"
                    f"Thank you,\n{signer}")
            email = {"to": ["davidprotein.joliet@unisco.com"], "cc": ["matthew.david@unisco.com", "logistics@davidprotein.com"],
                     "subject": f"[UNIS Action Request] RCV-01 | PO {po} delivered {md(d(L['drop_act']))}, not received", "body": body}
        elif kind in ("broker_late", "broker_confirm") and pick_emails(L):
            if kind == "broker_late":
                txt = (f"Checking on load {L['load']} for our PO {po} from {P.get('vendor','the vendor')}. It was due at {L.get('facility','the warehouse')} "
                       f"by {md(eta)} and our system does not show it delivered yet. Can you send the current status, the new delivery date and appointment, "
                       f"and what caused the delay? This material is on {trucks}, so we need it in before then.")
                subj = f"PO {po} | Load {L['load']} | late, need status and new delivery date"
            else:
                txt = (f"Confirming load {L['load']} for our PO {po} from {P.get('vendor','the vendor')}: pickup {md(d(L.get('pickup_plan')))} and delivery to "
                       f"{L.get('facility','the warehouse')} {md(d(L.get('drop_appt')))}. Can you confirm the truck is covered and on schedule for both? "
                       f"This material is on {trucks}, so please flag anything that could move the delivery as soon as you see it.")
                subj = f"PO {po} | Load {L['load']} | confirm pickup {md(d(L.get('pickup_plan')))} and delivery {md(d(L.get('drop_appt')))}"
            th = L.get("thread") or {}
            if th.get("not_ready"):
                txt = (f"Following up on {po}. The shipper flagged that the material may not be ready for the planned pickup, so can you get their firm ready date "
                       f"and rebook the pickup and the delivery as soon as they have it? This material is on {trucks}, so it has to be received at "
                       f"{L.get('facility','the warehouse')} before then; anything later puts that truck short.")
            email = {"to": th.get("to") or pick_emails(L), "cc": th.get("cc") or ["logistics@davidprotein.com"],
                     "subject": th.get("subject") or subj, "reply_to": th.get("reply_to"),
                     "body": f"Hi {th.get('names') or (L.get('broker','') + ' team')},\n\n{txt}\n\nThanks,\n{signer}"}
        actions.append({"po": po, "kind": kind, "why": why, "email": email})
    json.dump({"today": I["today"], "actions": actions, "blocked": rows}, open(outp, "w"), indent=1)
    for a in actions: print(a["po"], a["kind"], "| draft" if a.get("email") else "", a.get("skipped", ""), "|", a["why"])

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "-" else None, sys.argv[3] if len(sys.argv) > 3 else "short_watch_out.json")
