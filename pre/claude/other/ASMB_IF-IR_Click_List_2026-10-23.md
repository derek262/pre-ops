# ASMB Inbound: Click List, 2026-10-23
Source: Receipt Item 22.csv (272 rows, receipts 10/2 to 10/22 3:15 PM-6:04 PM). All writes verified by SuiteQL re-read.

## 1. Ready to Fulfill + Receive
1. **TO3086** (id 484705), received 10/22, FL -> ASMB. Ship and dropoff both set to 10/22.
   - 12ct PBCC cartons: **91,800 -> 122,000**, **re-specced PK0229 -> PK0294 (VIA 2179, same parent)**, assigned 122,000 on PK0294.
   - 4CT PBCC: **164,500 -> 108,500**, assigned 108,500 on PK0237.

## 2. Closed by edit, nothing to click
- **TO2798** (id 425299): PK0226 FB cartons ordered 44,000 -> 30,000 (= fulfilled/received). TO now **Received**. Every other line already matched the file exactly.
- **TO3096** (id 484913): already Received at 135,030 = file. Dropoff 10/20 -> 10/22 only.

## 3. Blocked (left untouched)
- **TO2953**: wrappers PK0220 1,242,213. Summit Cold holds 0; UNIS holds 587,013, still short. Other 3 lines already done.
- **TO2957**: egg white 12,600 (file rows are P320 = PT5455, TO line is PT5440). Neither spec is at UNIS - Chicago (PT5455 sits at FL, 71,050). Everything else matches.
- **TO3034**: (a) EPG-S ~10,000 (lots 26-156 x 8,000, 26-157 x 2,000): Anjou shows 14 / 0 on hand. (b) PBCC cartons: file 11,400, NetSuite fulfilled/received 10,300, Anjou holds 0 PK0294 for the last 1,100. All other lines match.
- **TO3090**: Peanut Oil. File 4,250 lb vs ordered 3,200 (1,016.22 done). FS2035 is not at Summit Cold. Other lines match.

## 4. No receipt in file
| TO | Ship | Dropoff | Note |
|---|---|---|---|
| TO2765 | 9/18 | blank | Egg White 39,600 fulfilled, 0 received. 5 weeks open, real gap. |
| TO3067 | 10/20 | 10/20 | PK0235 20,000 + PK0237 38,500, nothing fulfilled. |
| TO3095 | 10/19 | 10/22 | Not shipped yet. |
| TO3115 | 10/19 | blank | Tandem NC1681 24,840, not shipped yet. |
| TO3176 | 10/22 | 10/22 | SPB cartons + peanut extract, not shipped yet. |

## 5. Upstream items
- File rows with no TO line: Brown Butter BD-10337 120 lb and Cinnamon GCUS616 250 lb (TO2798 ref).
- 4CT PBCC: ASMB received 108,500 vs 164,500 ordered on TO3086. The other 56,000 has no home yet.
- Spec choice at truck-build ignores on-hand at the source: PK0229 (Wynalda) had 15,049 at FL vs 122,000 needed.
