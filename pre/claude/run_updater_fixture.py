import json
# Fixture for run_updater_tests.py: the live run TOs from the 12/1 dashboard (artifact version 27), trimmed to the
# fields run_updater.py reads. Save as make_fixture.py. Writes fixture.html and reg_empty.json.
L5135, L5179, IDM = "LT5135 · 12/7", "LT5179 · 12/14", "IDM 12/14"
NS = {"TO5158": {"s": "PF", "r": L5135}, "TO5159": {"s": "PF", "r": L5135}, "TO5160": {"s": "PF", "r": L5135},
      "TO5161": {"s": "PF", "r": L5179}, "TO5162": {"s": "PF", "r": L5179}, "TO5163": {"s": "PF", "r": L5179},
      "TO5164": {"s": "PF", "r": L5179}, "TO5165": {"s": "PF", "r": L5179}, "TO5166": {"s": "PF", "r": L5179},
      "TO5167": {"s": "PF", "r": L5179}, "TO5183": {"s": "PF", "r": L5179}, "TO5184": {"s": "RC", "r": L5179},
      "TO5185": {"s": "RC", "r": L5179}, "TO3408": {"s": "PF"}, "TO3409": {"s": "PF"}, "TO3410": {"s": "PF"},
      "TO5256": {"s": "PF", "r": IDM}, "TO5257": {"s": "PF", "r": IDM}, "TO5258": {"s": "PF", "r": IDM},
      "TO9999": {"s": "PF"}}
EXT = {"to": {"TO5160": {"dnStatus": "PICKED"}, "TO5161": {"dnStatus": "PICKED"}, "TO5165": {"dnStatus": "PACKED"},
              "TO5167": {"dnStatus": "PICKED"}, "TO5183": {"dnStatus": "LOADED"}, "TO5256": {"dnStatus": "IMPORTED"},
              "TO5257": {"dnStatus": "IMPORTED"}, "TO5258": {"dnStatus": None}},
       "osr": {"TO5165": {"appt": "2026-12-01"}, "TO5161": {"appt": "2026-12-01"}, "TO5167": {"appt": "2026-12-01"},
               "TO5183": {"appt": "2026-11-30"}, "TO5160": {"appt": "2026-12-01"}},
       "extra": [{"id": "TO3408", "run": L5179, "route": "Barchemy → ASMB", "pu": "2026-12-07", "dr": "2026-12-08"},
                 {"id": "TO3409", "run": L5179, "route": "Barchemy → ASMB", "pu": "2026-12-09", "dr": "2026-12-10"},
                 {"id": "TO3410", "run": L5179, "route": "Barchemy → ASMB", "pu": "2026-12-14", "dr": "2026-12-15"}],
       "shared": {"TO5160": [L5135, L5179]}}
def u(st, sh=None): return {"unis": {"status": st, "shipped": sh}}
NSD = {"TO5184": {"drop": "2026-12-01", "ifs": [["IF6394", "2026-11-30", "2026-11-30"]], "irs": [["IR4711", "2026-12-01", "2026-12-01"]], "owl": "2026-12-01"},
       "TO5185": {"drop": "2026-11-30", "ifs": [["IF6388", "2026-11-30", "2026-11-30"]], "irs": [["IR4712", "2026-12-01", "2026-12-01"]]},
       "TO5183": {"drop": "2026-11-24", "ifs": [], "irs": [], "wh": u("LOADED")},
       "TO5163": {"drop": "2026-11-30", "ifs": [], "irs": [], "owl": "2026-11-30", "ad": "2026-11-30", "wh": {**u("SHIPPED", "2026-11-30"), "nulogy": {"in": "2026-11-30"}}},
       "TO5161": {"drop": "2026-12-01", "ifs": [], "irs": [], "wh": u("PICKED")},
       "TO5160": {"drop": "2026-11-30", "ifs": [], "irs": [], "owl": "2026-11-30", "ad": "2026-11-30", "wh": u("PICKED")},
       "TO5159": {"drop": "2026-11-30", "ifs": [], "irs": [], "owl": "2026-11-30", "ad": "2026-11-30", "wh": u("SHIPPED", "2026-11-30")},
       "TO5167": {"drop": "2026-12-01", "ifs": [], "irs": [], "wh": u("PICKED")},
       "TO5164": {"drop": "2026-11-30", "ifs": [], "irs": [], "owl": "2026-11-30", "ad": "2026-11-30", "wh": u("SHIPPED", "2026-11-30")},
       "TO5162": {"drop": "2026-11-30", "ifs": [], "irs": [], "owl": "2026-11-30", "wh": {"nulogy": {"in": "2026-11-30"}}},
       "TO5158": {"drop": "2026-11-30", "ifs": [], "irs": [], "owl": "2026-11-30", "ad": "2026-11-30", "wh": {**u("SHIPPED", "2026-11-30"), "nulogy": {"in": "2026-11-30"}}},
       "TO5165": {"drop": "2026-12-01", "ifs": [], "irs": [], "wh": u("PACKED")},
       "TO5166": {"drop": "2026-11-30", "ifs": [], "irs": [], "owl": None, "wh": u("SHIPPED", "2026-11-30")},
       "TO5256": {"drop": "2026-12-03", "ifs": [], "irs": [], "wh": u("IMPORTED")},
       "TO5257": {"drop": "2026-12-03", "ifs": [], "irs": [], "wh": u("IMPORTED")},
       "TO5258": {"drop": "2026-12-03", "ifs": [], "irs": [], "wh": None}}
RULES = """const RULES = {
  goal: {date:'2026-12-01', drop:'2026-12-01'},
  untagged: [],
  runs: {
    'IDM 12/14':{coman:'IDM',build:'2026-12-14',dropDead:'2026-12-11'},
    'LT5135 · 12/7':{coman:'ASMB',build:'2026-12-07',dropDead:'2026-12-01'},
    'LT5179 · 12/14':{coman:'ASMB',build:'2026-12-14',dropDead:'2026-12-08'}
  },
  pages: {}
};"""
html = "<script>\n" + RULES + "\nconst NS = " + json.dumps(NS) + ";\nconst NSASOF = \"x\";\nconst EXT = " + json.dumps(EXT) + \
       ";\n/* EXT:end */\nconst NSD = " + json.dumps(NSD) + ";\nconst BASE = {};\n</script>"
open("fixture.html", "w").write(html)
json.dump({"mode": "shadow", "channel": "C09V4T29R3J", "shadow_dm": "U091GPHBKPV", "runs": {}}, open("reg_empty.json", "w"))
