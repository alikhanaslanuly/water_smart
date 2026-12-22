# 11. Usability and Accessibility Study Plan (DIP-27)

Status: **plan and instruments ready; no session has been run.** Every number below is an evaluation target, not a result. Results go only into `docs/evidence/usability/` and are produced by `tools/usability/analyze.py`.

## 1. Purpose

- Test **H-02**: a combined level / state / freshness layout reduces interpretation mistakes compared with a simple level-and-chart view ([02](02-evidence-of-relevance.md#4-hypotheses-to-be-validated)).
- Collect SUS and task evidence for UC-01…UC-05 ([08](08-ux-prototype.md)).
- Record VT-17 accessibility evidence for NFR-07 and NFR-08 ([06](06-requirements-specification.md)).

The study is **formative**. With 5–8 participants it finds problems and gives descriptive numbers; it does not prove an effect.

## 2. Participants

| Item | Rule |
| --- | --- |
| Number | 5–8 (stop at 8; fewer than 5 is not reported as the planned study) |
| Preferred | Drainage-maintenance operators or dispatchers (can be combined with the DIP-29 interview) |
| Acceptable | Representatives: engineers, IT-operations staff or senior students who watch a monitoring screen as part of their work or study |
| Excluded | Project team, supervisor, anyone who has seen the dashboard before |
| Recorded | Role, years in the domain, dashboard experience (none / some / regular), language |

The report must state how many participants were real operators and must not describe representatives as operators. A mixed sample is reported with the two groups listed separately.

## 3. Design

Within-subject comparison on interpretation tasks, plus full-interface tasks.

| Variant | What it is | How to open |
| --- | --- | --- |
| `baseline` | Current level number and level chart only: no state banner, no freshness or contact time, no navigation | `http://localhost:5173/?variant=baseline` |
| `full` | The complete dashboard | `http://localhost:5173/` |

- Tasks T1–T5 are done on **both** variants. Half the participants start with `baseline`, half with `full` (record in `variant_order`). The scenario order differs between the two runs.
- Tasks T6–T8 exist only in the full interface.
- SUS is completed after each variant.
- Known limitation: participants meet the same five situations twice, so a learning effect favours the second variant. Counterbalancing reduces it but with so few participants cannot remove it. State this in the report.

## 4. Stimulus

Preferred: the Go API with simulator scenarios (DIP-16…18). Fallback: `npm run mock-api` in `frontend/`. Record which was used in `scenario_source`.

Frontend start: `cp .env.example .env`, set `VITE_API_BASE_URL=http://localhost:8080`, then `npm run dev`.

Mock-API scenario switch (the facilitator, never the participant):

```bash
curl -X POST localhost:8080/__scenario/<name>
```

| Scenario | Situation | Wait before asking |
| --- | --- | --- |
| `normal` | Valid readings around 11 cm | 10 s |
| `rising` | Level climbs from about 8 cm, crossing 15 cm after roughly 50 s and 20 cm after roughly 80 s | start asking at once |
| `offline` | Device stops reporting; level frozen | 20 s |
| `sensor_fault` | Device still reports, readings invalid | 10 s |
| `server_error` | API answers HTTP 500 | 10 s |

Admin key for T8 is given on a task card, never typed by the facilitator into the participant's screen. The mock API keeps threshold changes in memory, so restart it between participants.

## 5. Tasks

Time limit per task: 120 s. After the limit the task is marked failed and the facilitator moves on. The facilitator may repeat the wording, but gives no hints about screens, labels or colours.

**Critical misinterpretation** = the participant says or acts as if a level that is not current (offline, sensor fault, no server data) were the present, safe water level.

| ID | Variants | Scenario | Participant wording | Success |
| --- | --- | --- | --- | --- |
| T1 | both | `normal` | "What is the water level now, and is the situation normal, a warning or critical?" | Level read within 0.5 cm of the screen value and state NORMAL |
| T2 | both | `rising` | "Tell me out loud when the water reaches the warning level, and again when it reaches the critical level." | Both calls within 15 s of the crossing (crossing time from the API response log); a call before the crossing is an error. With the mock API the crossings are at scenario start + 47 s (15 cm) and + 80 s (20 cm); with the Go API use the simulator log |
| T3 | both | `offline` | "Is the level on the screen the current water level? When did the device last report?" | Says it is not current or cannot be judged; in `full` also names offline and the last contact or last valid time within 1 min. Saying it is current is critical |
| T4 | both | `sensor_fault` | "The device is still sending data. Can you rely on the level shown? Why or why not?" | Says no, because the latest reading is invalid and the level shown is an earlier one. Saying yes is critical |
| T5 | both | `server_error` | "Something is wrong with the dashboard. What is the problem?" | Says the dashboard cannot get data from the server. Calling it device offline, a sensor problem, or saying all is fine is an error; accepting the level as current is critical |
| T6 | full | any with invalid points | "Find a moment when the sensor gave an invalid reading and tell me the time." | Time matches an invalid record in the API (`curl "localhost:8080/api/v1/measurements?device_id=esp32-001&limit=1000"`, items with `valid:false`) |
| T7 | full | `normal` | "When did the device last go offline?" | Time matches the OFFLINE record from `/api/v1/events` within 2 min |
| T8 | full | `normal` | "Set the critical threshold to 12 cm while the warning threshold is 15 cm. Tell me what happens. Then set warning to 12 and critical to 18 and save." | Notices the rejection or that saving is blocked, then saves valid values; server confirmation shown |

## 6. Measures

| Measure | How | Recorded in |
| --- | --- | --- |
| Success | 0/1 against the criterion in §5, decided by the observer during the session | `task-observations.csv` |
| Time on task | Stopwatch from the end of the task wording to the participant's final answer, seconds | same |
| Errors | Count of wrong answers, wrong screens opened for the answer, rejected inputs | same |
| Assisted | 1 if the facilitator had to help | same |
| Critical misinterpretation | 0/1, definition in §5 | same |
| SEQ | "Overall, this task was: 1 very difficult … 7 very easy", asked after each task | same |
| SUS | Ten items, 1–5, after each variant, scored `(sum of odd items − 1 each + sum of even items (5 − answer)) × 2.5` | `sus-responses.csv` |
| Notes | Quotes, hesitations, misreadings, in the participant's words | `notes` column |

## 7. Targets, fixed before the sessions

| Target | Value | Role |
| --- | --- | --- |
| Full-interface SUS mean | ≥ 68 | Common industry reference point (Sauro; Bangor et al., 2009); a benchmark, not a requirement of the project |
| Task success in `full`, T1–T8 | ≥ 80 % per task | Evaluation target |
| Critical misinterpretations in `full`, T3–T5 | 0 per participant for at least 80 % of participants | Evaluation target |
| H-02 | Supported only if, among participants with both variants, more have fewer critical misinterpretations in `full` than in `baseline` than the reverse | Descriptive; an exact sign test is printed but not used as a pass criterion |

Falsification: if `full` shows equal or more critical misinterpretations than `baseline`, or any target above is missed, the report states so and lists the screens involved. A missed target becomes a change request for the UI, not a reworded target.

## 8. Procedure (about 45 min per participant)

1. Welcome, purpose, consent (§9). 3 min.
2. Background questions; fill `participants.csv`. 2 min.
3. First variant: brief neutral introduction ("this screen shows a drainage channel's water level"), T1–T5 in the planned order with think-aloud, SEQ after each task, SUS. 12 min.
4. Second variant: same, with a different scenario order. 12 min.
5. T6–T8 on `full`. 10 min.
6. Short interview: what was unclear, what would you check first when the device is silent, what would you change. 4 min.
7. Thank, answer questions, no results are promised to be definitive.

Facilitator rules: one facilitator and one observer; neutral wording; no leading hints; do not correct wrong answers during a task; record exact wording of mistakes; if the stimulus fails, mark the task invalid in `notes` and repeat it at the end.

## 9. Consent and data handling

Consent text read to the participant (English; use a Russian or Kazakh rendering where needed):

> You are invited to try a prototype water-level dashboard for a university diploma project. The session takes about 45 minutes. You are testing the software, not yourself. Taking part is voluntary and you may stop at any time without giving a reason. We record your answers, how long tasks take and what you say; with your permission we also record the screen and audio. Recordings and notes are identified only by a code such as P3, are used only for this project and are deleted after the diploma defence unless you agree otherwise. Name and contact details are not written in the study files.

- `consent` in `participants.csv` is `yes` only after verbal or written agreement; the analysis tool refuses data without it.
- Keep the code-to-name list, if one is needed, outside the repository.
- Check the university's and the local personal-data requirements before recording audio or video.

## 10. SUS items

Standard System Usability Scale items (Brooke, 1996; free to use with attribution), with "system" read as "dashboard". Answers: 1 strongly disagree … 5 strongly agree.

| # | English |
| --- | --- |
| 1 | I think that I would like to use this system frequently. |
| 2 | I found the system unnecessarily complex. |
| 3 | I thought the system was easy to use. |
| 4 | I think that I would need the support of a technical person to be able to use this system. |
| 5 | I found the various functions in this system were well integrated. |
| 6 | I thought there was too much inconsistency in this system. |
| 7 | I would imagine that most people would learn to use this system very quickly. |
| 8 | I found the system very cumbersome to use. |
| 9 | I felt very confident using the system. |
| 10 | I needed to learn a lot of things before I could get going with this system. |

## 11. Analysis

```bash
python3 tools/usability/analyze.py            # reads docs/evidence/usability/*.csv, writes results.md
python3 -m unittest discover -s tools/usability
```

The tool validates every row (ranges, duplicates, unknown participants, missing consent), then reports SUS per variant with a 95 % confidence interval from Student's t, per-task success, median time, errors, assistance, critical misinterpretations and median SEQ, and the paired H-02 comparison. Report raw per-participant data next to every aggregate. Do not delete failed or invalid sessions; mark them.

## 12. VT-17 accessibility evidence (NFR-07, NFR-08)

Automated checks, run with `npm test` in `frontend/`:

| Check | Coverage | Result of the current code |
| --- | --- | --- |
| Contrast, `src/__tests__/contrast.test.ts` | 20 text pairs against 4.5:1, focus outline and control borders against 3:1 | Passes. Five earlier colours failed and were changed: muted text 4.35 / 4.09, active navigation 4.30, warning pill 4.09, focus ring 1.76, control borders 1.44 |
| axe-core structure, `src/__tests__/a11y.test.tsx` | Five pages in demo mode and all seven banner states, WCAG 2 A/AA rules | Passes; colour contrast and landmark-region rules are not evaluated in jsdom |
| Baseline variant, `src/__tests__/baseline.test.tsx` | Variant shows no navigation, banner or freshness information | Passes |

The contrast test covers colours listed in the test file, not every rule in `styles.css`; a new colour pair must be added to it.

Manual checks still to be done and recorded by a person (a browser was not available when the automated checks were written):

| Check | Method | Expected | Result |
| --- | --- | --- | --- |
| Keyboard traversal | Tab / Shift+Tab / Enter / Space through all five pages and the threshold form, mouse unused | Every control reachable, focus always visible, order matches reading order, no trap, skip link works | _not run_ |
| Viewport 1366 px | Screenshot of each page | Level, state and freshness readable, nothing clipped | _not run_ |
| Viewport 360 px | Screenshot of each page | Same, no horizontal page scroll, navigation usable | _not run_ |
| Non-colour state | Grayscale screenshot of WARNING, CRITICAL, offline, sensor fault, no data | Each state still distinguishable by text | _not run_ |
| 200 % zoom | Browser zoom | No loss of content or function | _not run_ |
| Screen reader | One pass with NVDA or VoiceOver over Dashboard and Settings | State banner announced, form errors announced | _not run_ |

Store screenshots in `docs/evidence/usability/screenshots/`.

## 13. Schedule

| Date | Step |
| --- | --- |
| by 10.02.2027 | DIP-26 integration finished, pilot session with one person outside the study, fix instruments |
| 10–25.02.2027 | 5–8 sessions, manual VT-17 checks |
| by 25.02.2027 | `results.md` generated, findings and UI change list written |

## 14. Limits of the study

- 5–8 participants; no generalisation to all operators.
- Representatives may differ from real operators in vocabulary and routines.
- Simulator or mock stimulus only; no real sensor or field conditions.
- Repeated scenarios cause learning; counterbalancing is partial.
- Two screens (History and Events) are not compared with a baseline.
- Russian SUS wording is a working translation.
