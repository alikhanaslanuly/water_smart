# Operator Interview Kit & October Expert Confirmations (DIP-29)

Status: **outreach kit ready; operator interview scheduled after 2027-01-05; E-01…E-03 confirmations pending.**  
Full methodology & audit protocol: [`../12-operator-interview-and-evidence-audit.md`](../12-operator-interview-and-evidence-audit.md).  
Source of October records: [`../evidence/interview-records-2026-10-21.md`](../evidence/interview-records-2026-10-21.md).

---

## 1. Short outreach message (for a drainage, sewerage, or pump maintenance operator)

> Hello [Name],  
> I am Nursultan Mukhidinov, a student at Astana IT University (SE-2409). For our diploma project, our team is building an educational prototype for monitoring water levels in drainage channels and sumps.  
> After 5 January, we would be grateful for 30–40 minutes (online or in person) to hear how you currently monitor water levels and pumps and to show you our dashboard prototype. This is a student project (not a commercial product), and we cite names or roles only with permission.  
> Would a short conversation in January work for you?

---

## 2. Eight open questions for the operator interview (after 5 January 2027)

Ask open questions first without revealing project defaults (`5 s`, `15 s`, `15/20 cm`) until after the respondent gives their own answer.

1. **How do staff on your sites currently learn that the water level in a drainage channel, manhole, or sump has started rising?** *(H-01: current workflow & detection delay)*
2. **Can you walk us through the most recent case where water rose to a dangerous level: how long did it take to notice, and how did you find out?** *(H-01: real incident awareness gap)*
3. **If a remote water-level sensor stops sending readings, after how many seconds or minutes do you treat it as a problem, and what is your first action?** *(H-04 / D-01: offline timeout tolerance)*
4. **How do you distinguish between "lost communication with the sensor" and "communication works, but the sensor reading looks wrong", and how do your actions differ?** *(FR-09 / NFR-09: OFFLINE vs SENSOR FAULT)*
5. **Which status labels on a monitoring screen would be immediately clear to you — such as `OFFLINE`, `NO DATA`, `SENSOR FAULT`, or `STALE DATA` — and which one demands the fastest response?** *(UX wording, UC-01 / UC-04)*
6. **How many false warnings per shift or per week are tolerable before duty staff start ignoring alerts?** *(FR-04 hysteresis, H2 false alarm tolerance)*
7. **Would an approximate estimate of "minutes remaining until the critical level" be useful to you, and under what conditions would you trust it?** *(FR-10 / H2 forecast usefulness)*
8. **On which device (phone in the field vs control-room monitor) would you check such a screen, and what must be proven before you would trust it on a real site?** *(NFR-07 / NFR-08 mobile 360 px, real-site limits)*

---

## 3. Confirmation messages for October expert interviews (E-01…E-03, from `docs/evidence/interview-records-2026-10-21.md`)

Save replies as `docs/evidence/confirmations/E-01-confirmation.png` (or `.pdf` / `.txt`), `E-02-confirmation.*`, `E-03-confirmation.*` and update the confirmation table in `docs/evidence/interview-records-2026-10-21.md`.

### E-01 — Abdullayev Shynggys (Front-End Developer)

> Hello Shynggys, thank you for your interview on 21 October 2026 for our Astana IT University diploma project (Smart Drainage System). We have attached the written record of your answers (`docs/evidence/interview-records-2026-10-21.md`, section E-01). Please reply "Confirmed" or let us know anything that should be corrected. We plan to include your name and role in our pre-defense report and project repository.

### E-02 — Tungatarov Erzhigit Erbatyrovich (Executive Director, Kokshetau Zhylu)

> Hello Erzhigit Erbatyrovich, thank you for your interview on 21 October 2026 for our Astana IT University diploma project (Smart Drainage System). We have attached the written record of your answers (`docs/evidence/interview-records-2026-10-21.md`, section E-02). Please reply "Confirmed" or let us know anything that should be corrected. We plan to include your name and role in our pre-defense report and project repository.

### E-03 — Karim Kazhymukan Baimuratuly (IoT Specialist & STEM Teacher)

> Hello Kazhymukan Baimuratuly, thank you for your interview on 21 October 2026 for our Astana IT University diploma project (Smart Drainage System). We have attached the written record of your answers (`docs/evidence/interview-records-2026-10-21.md`, section E-03). Please reply "Confirmed" or let us know anything that should be corrected. We plan to include your name and role in our pre-defense report and project repository.

---

## Tracking status (honest record)

| Item | Status | Planned date |
| --- | --- | --- |
| Outreach message & 8 open questions | Ready to send | Send by 2026-12-25 |
| Operator interview session (O-01) | Not conducted yet | After 2027-01-05 (before 2027-02-25) |
| Confirmations E-01, E-02, E-03 | Pending replies | Send by 2026-12-25 |
