# Completed production runs log

Rule (Derek 12/7): a run leaves the Production Readiness Dashboard 5 business days after its build date. Its trucks leave the Trucks tab, and it is logged here and in the dashboard's Run log (Scorecard, global view). The engine hides runs automatically (archivedK in the dashboard); the daily refresh freezes each newly archived run into the RUNLOG.runs data block in the same publish, so its result survives once its TOs fall out of the NetSuite pull window, and adds a row below.

Row fields: run | co-man | build | SLA | trucks | on time to SLA (n of m) | what went wrong | archived on.

| Run | Co-man | Build | SLA | Trucks | On time to SLA | What went wrong | Archived |
|---|---|---|---|---|---|---|---|
| LT5135 · 12/7 | Assemblers (McCook IL) | 12/7 | 12/1 | 3 | 67% (2 of 3) | TO5159 rejected at ASMB 11/30 (rodent droppings on UNIS freight; acid casein and erythritol on board), reworked at UNIS and redelivered 12/2, after the 12/1 SLA; Arrive had also moved its delivery from 11/25 to 11/30 | 12/15 |
| HS 12/7 | Hershey Creamery (Harrisburg PA) | 12/7 | 12/7 | 2 | 0% (0 of 2) | Both trucks delivered 12/9, two days after the 12/7 SLA | 12/15 |
