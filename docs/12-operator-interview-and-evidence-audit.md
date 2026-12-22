# 12. Operator Interview and Evidence Audit (DIP-29)

Status: **plan, instruments and audit tool ready. No operator interview has been held. The three expert confirmations (H-07) are still pending.** Nothing below is a finding about operators.

## 1. Purpose and limits

| Aim | Hypothesis / risk | What it can establish |
| --- | --- | --- |
| Observe how level awareness works today at a real site | H-01 | One person's description of current practice and remembered incidents |
| Review the timeout and wording | H-04, D-01 | One operator's stated tolerance for missed reports and their reading of OFFLINE / NO DATA / STALE DATA / SENSOR FAULT |
| Confirm the written records of 21 Oct 2026 | H-07, R-09 | Whether E-01…E-03 accept their records |

One interview is an anecdote from one site. It can open or sharpen a requirement; it does not validate the 15 s timeout, the 15/20 cm demonstration thresholds, or the usefulness of the system in practice. The report must say "n = 1" (or the real number) next to every operator-derived statement.

## 2. Who

- Target: 1–3 drainage operators or dispatchers; one is enough to meet the DIP-29 acceptance condition, more strengthens it.
- Route: through the contact established for E-02 (Kokshetau Zhylu) or the supervisor. Do not claim a site, an agreement or deployment that was not given.
- Record each person as O-01, O-02, … with role, employer type, years of experience, and whether name and position may be cited. If not, cite role only.
- An operator who also takes the DIP-27 tasks is a usability participant and an interviewee; keep the two records separate and give two IDs (for example P4 and O-01) with a note linking them.

## 3. Format (45–60 min, one facilitator, one note-taker)

| Part | Time | Content |
| --- | --- | --- |
| A. Current practice | 20 min | Questions A1–A5 |
| B. Requirements and wording | 15 min | Questions B1–B7 |
| C. Dashboard walkthrough | 15 min | Five scenarios with the mock API or the Go API simulator, questions C1–C3 |
| D. Close | 5 min | Questions D1–D3; consent check; confirmation procedure |

## 4. Question guide

Ask open questions first, probe afterwards, show project defaults only after the operator has given their own answer.

| # | Question | Probes | Feeds |
| --- | --- | --- | --- |
| A1 | How do you find out the water level in a channel or reservoir today? | Who, how, with what equipment, which locations | H-01 |
| A2 | How often is each location checked, and what makes you check it more often? | Rain forecast, complaints, night and weekend | H-01 |
| A3 | Tell me about the last time a level became dangerously high. How did you learn about it? | Time between the event and your awareness, who told you | H-01 |
| A4 | What do you do when you learn a level is high? | Who is informed, in what time, what is written down | R-01, scope |
| A5 | Is there any remote measurement at your sites now? | Existing SCADA or sensors, what they do when they stop | H-01, comparison in 04 |
| B1 | If a remote level device stopped reporting, how long would you wait before treating it as a problem? Then: the project assumes 15 s with reports every 5 s. | What would a false alarm cost, what would a missed one cost | H-04, D-01 |
| B2 | How often must the level be refreshed for your decisions? | Rapid rise vs slow change | FR-01 |
| B3 | For a channel you know, which levels would you call warning and critical, and who sets them? | Units, reference point, seasonal change | FR-15, thresholds are demo values |
| B4 | What do these words mean to you: OFFLINE, NO DATA, STALE DATA, SENSOR FAULT? Which would you act on first? | Wording they would choose instead | FR-09, NFR-09, [08](08-ux-prototype.md) |
| B5 | When data are missing, what do you do first? | Call, drive out, wait, check a second source | UC-04 |
| B6 | How many false alarms a day or week would you tolerate before ignoring the system? | Alarm fatigue | FR-04 hysteresis, R-07 |
| B7 | Would an estimate of time to critical level be used? How? | Trust, what action it would trigger | FR-10, H-05 |
| C1 | For each scenario (normal, rising, offline, sensor fault, server error): what do you think is happening, and what would you do? | Think aloud, no hints | H-02, UC-01, UC-04 |
| C2 | What on the screen helped, what confused you, what is missing? | Layout, terminology, language (Russian, Kazakh) | [08](08-ux-prototype.md) |
| C3 | Where and on which device would you look at it, and do you or your colleagues have difficulty with colours, small text or shared screens? | Phone, desk monitor, control-room display | NFR-07, NFR-08 |
| D1 | What would you need to see before trusting a system like this at a real site? | Tests, pilot period, maintenance | E-02 Q5, scope |
| D2 | What did we not ask that we should have? | | |
| D3 | Who else should we speak to? | | |

Facilitator rules: do not suggest answers; do not defend the design; write quotes in the person's words and mark interpretations as such; separate "stated" from "observed"; if the person does not know, record "does not know".

## 5. Rules fixed before the interview

| Topic | Rule |
| --- | --- |
| H-01 | Supported (anecdotally) if the operator describes at least one incident where awareness came from the next scheduled check or an outside report. Not supported if continuous remote monitoring already covers the relevant sites. Either way report it as n = 1 from one site |
| H-04 | The operator's own number in B1 is recorded. If it differs from 15 s by more than a factor of two, open a change request on D-01 and rerun VT-08 with the new value; otherwise state that the 15 s default was not contradicted, not that it was validated |
| Thresholds | Values the operator gives are site-specific; record them, do not adopt them as defaults |
| Wording | If the operator does not tell OFFLINE, NO DATA and SENSOR FAULT apart, or reads a frozen level as current, raise it as a UI defect against FR-09 |
| Claims | No statement of "validated by operators", "client agreement" or "deployment" unless the record supports it word for word |

## 6. Records

Use `docs/evidence/operator-interviews/O-00-record-template.md` and save each interview as `O-01-YYYY-MM-DD.md` next to it. Keep the consent status, the verbatim answers, the "how answers were used" table and the confirmation row. Audio or video, if any, stays outside the repository.

Consent text (use a Russian or Kazakh rendering where needed):

> We are students of Astana IT University working on a diploma project on water-level monitoring. We would like to ask you about how water levels are monitored in your work and to show you a prototype. Taking part is voluntary and you may stop or skip any question. We will write down your answers. We will cite your name and position only if you agree; otherwise we cite your role only. The prototype is a student project and is not offered as a ready-to-use product. We will send you the written record so you can correct it.

Request message for the contact person:

> Hello, [Name]. We are three students of Astana IT University building a small water-level monitoring prototype for a diploma project. We would like to speak for 45–60 minutes with someone who works with drainage or water-level monitoring about current practice and to show them the prototype. We can come to you or talk online. Please tell us whether this is possible and with whom.

## 7. Confirming E-01…E-03 (H-07, R-09)

1. Send each respondent the written record and the message from the "Respondent confirmation" section of [the interview records](evidence/interview-records-2026-10-21.md), and enter the sent date in that table.
2. Save the reply as `docs/evidence/confirmations/E-0X-confirmation.png` (or `.pdf`, `.txt`) and enter its date in the table.
3. If a respondent corrects something, change the record, keep the original PDF, and note the change and date under the table.
4. Run the audit (below). An entry marked confirmed without a file, or marked pending with a file, is reported as an error.

Until a reply is received the records are described as "recorded, not confirmed".

## 8. Evidence audit

```bash
python3 tools/evidence/audit.py              # writes docs/evidence/audit-report.md, exit code 1 if errors
python3 -m unittest discover -s tools/evidence
```

The tool needs only Python 3; the PDF comparison needs `pdftotext` (poppler) and is skipped without it.

| Check | Counted as an error |
| --- | --- |
| Relative links and heading anchors in `README.md` and `docs/**/*.md` | Target file or anchor missing |
| IDs (FR, NFR, VT, DIP, H, D, R, ADR, E, V, UC, S, T) referenced but never opening a table row or heading, or a bold list label for sources | Yes |
| Every question and answer in `interview-records-2026-10-21.md` against the source PDF (hyphenation ignored) | Not found verbatim |
| Confirmation table against files in `docs/evidence/confirmations/` | Confirmed without a file, or pending with a file |
| Placeholders (`[date]`, `TBD`, `pending`…) and status phrases ("mock data", "not yet connected"…) | No, listed for review |

The tool checks form and traceability. It cannot tell whether a statement is true.

### Findings of the audit run (December 2026)

| Finding | Detail | Action |
| --- | --- | --- |
| Links and anchors | No broken relative link or anchor in 15 files | none |
| Interview records vs PDF | All 32 questions and answers appear verbatim in the PDF | none |
| Test IDs VT-01…VT-17 | Referenced throughout the documents but defined only as one-line labels inside the traceability table of [06](06-requirements-specification.md); no row or heading gives a test its scenario, procedure, pass condition, evidence file and status | Add a VT table to [09](09-verification-and-evaluation-plan.md) (owner of 09) |
| Confirmations | E-01, E-02, E-03 pending; the dates the records were sent are blank | Send and file replies (§7) |
| Dangling reference | R-09 cited "evidence file §7"; the file has no numbered sections | Fixed: now cites the "Respondent confirmation" section |
| Stale status | V-02 in [02](02-evidence-of-relevance.md) said the UI was not connected to the Go API | Updated to the state after DIP-26 (checked against a mock API only) |
| Statements to re-check at Pre-Defense 2 | Lines listed in section 6 of `audit-report.md` (mock-data and "pending" wording in 01, 05, 07, 08, 10, README) | Re-read after DIP-18 and DIP-26 are verified against the Go service |

Re-run the audit before each submission and attach `audit-report.md`.

## 9. Schedule

| Date | Step |
| --- | --- |
| by 10.02.2027 | Send confirmation messages to E-01…E-03; request the operator interview |
| 10–25.02.2027 | Hold the interview, fill the record, send it for confirmation |
| by 25.02.2027 | Update H-01 and H-04 in [02](02-evidence-of-relevance.md), rerun the audit |
