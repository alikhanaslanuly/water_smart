# 13. Project Plan

Plan for January and February 2027, written on 24 Dec 2026. Hours, probabilities and unmarked costs are estimates of the team and are reviewed at every sprint review. Prices are in [12, section 5](12-hardware.md#5-parts-and-prices), the backlog is in [06, section 7](06-requirements-specification.md#7-prioritised-product-backlog).

A: Alikhan, B: Bekarys, N: Nursultan.

## 1. Effort estimate

Three points in hours: O optimistic, M most likely, P pessimistic. `E = (O + 4M + P) / 6`, `SD = (P − O) / 6`.

| Task | O / M / P | E | SD | Weeks | Owner | Depends on |
| --- | --- | --- | --- | --- | --- | --- |
| PB-01 Buy the sensor and ESP32, assemble the stand | 8 / 12 / 22 | 13.0 | 2.3 | 5–6 | A | Delivery of parts |
| PB-02 Run the firmware on the real board, three 2-minute outages | 6 / 10 / 18 | 10.7 | 2.0 | 6–7 | A | PB-01 |
| PB-03 Calibration (50 readings), 10 filling runs, filter comparison H1 | 8 / 12 / 20 | 12.7 | 2.0 | 7–8 | A | PB-01, PB-02 |
| PB-04 Clean-clone start and check of all five screens on the live API | 4 / 6 / 10 | 6.3 | 1.0 | 5 | B | – |
| PB-05 Measure end-to-end delay, at least 20 runs | 4 / 6 / 11 | 6.5 | 1.2 | 6 | B | PB-04 |
| PB-06 Full delivery experiment H3, 10 repeats per condition | 8 / 12 / 20 | 12.7 | 2.0 | 7–8 | B | PB-04 |
| PB-07 Final report, slides, demo video and rehearsals | 18 / 24 / 36 | 25.0 | 3.0 | 6–10 | A, B, N | All results |
| PB-08 Archive import, API endpoint and Live / Archive switch | 14 / 20 / 32 | 21.0 | 3.0 | 6–8 | B, N | Terms of use |
| PB-09 Early-warning experiment H2 on stand data and the March 2026 flood shape | 8 / 12 / 20 | 12.7 | 2.0 | 8–9 | N | PB-03; else simulator |
| PB-10 Usability sessions with 5–8 people and an operator interview | 12 / 18 / 30 | 19.0 | 3.0 | 8–9 | N | PB-04, participants |
| PB-11 Explanation of archive data by a language model | 8 / 14 / 26 | 15.0 | 3.0 | 9 | B, N | PB-08 |
| PB-12 Indicative water-quality card (temperature, TDS) | 8 / 14 / 24 | 14.7 | 2.7 | 9–10 | A | PB-01 |

Total 169 hours: Must 87, Should 53, Could 30. Combined SD 8 hours, 90% estimate about 180 hours. Capacity from 28 Dec to 7 Feb: 3 students × 12 hours × 6 weeks = 216 hours, reserve about 47 hours.

By person: Alikhan 59, Bekarys 55, Nursultan 54 hours. PB-07 is divided equally, PB-08 and PB-11 are 60% Bekarys and 40% Nursultan.

**Critical path:** PB-01, PB-02, PB-03, PB-07. The other tasks can run on the simulator.

## 2. Weekly plan and sprints

One week is one sprint: planning call on Monday, demo and review on Sunday.

| Week | Dates | Sprint goal | Result and milestone |
| --- | --- | --- | --- |
| 1–3 | 30 Nov – 20 Dec | Problem, related work, data search, list of sensors | Kazhydromet files collected. Done |
| 4 | 21 – 27 Dec | Contract v1.1, API, database, simulator, firmware logic, CI, design documents | **M1:** prototype approved by the supervisor on 24 Dec; updated design documents |
| 5 | 28 Dec – 3 Jan | A: buy the sensor and the board, prepare the vessel. B: clean start, five screens. N: invite test participants | Parts bought; log of the clean start (VT-15) |
| 6 | 4 – 10 Jan | A: assemble the stand, first run on the board. B: delay test, archive table. N: slides, mockup of the switch | First real reading on the dashboard (VT-01); delay report (VT-13) |
| 7 | 11 – 17 Jan | A: three outages on the board, start calibration. B: H3 runs. N: archive switch | **M2:** demonstration of the prototype, preliminary date 14 Jan |
| 8 | 18 – 24 Jan | A: 50 readings and 10 filling runs. B: finish H3. N: flood scenario, usability sessions | Raw data and MAE (VT-14); H3 table (VT-11); archive ready (VT-18) |
| 9 | 25 – 31 Jan | A: compare filters, H1. B, N: model explanation if there is time. N: H2, interview | **M3:** H1, H2, H3 reported; feature freeze on 31 Jan |
| 10 | 1 – 7 Feb | All: final report, video, two rehearsals, corrections | **M4:** final version, demonstration from a clean clone |

## 3. Definition of done

- The acceptance criterion is met and CI passes.
- The author has reviewed the pull request.
- The card has links to the pull request and to the evidence.
- A result without hardware is marked "simulation".

## 4. Risks in numbers

Expected loss is the probability multiplied by the impact. IDs continue the register in [10](10-project-management-and-risks.md#6-risk-register).

| ID | Risk | P | I | Impact | Expected loss | Owner | Response | Trigger |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R-01 | Sensor or board arrives late: holidays, and one local shop is closed until 7 January | H 40% | H | 14 h, 8,000 ₸ | 5.6 h, 3,200 ₸ | A | Mitigate: buy JSN-SR04T and the board from local stock now, do not wait for the mail | Not received by 8 Jan: show the simulator demo and move calibration one week |
| R-02 | Walls of the vessel or the blind zone disturb the readings | M 30% | H | 12 h, 5,000 ₸ | 3.6 h, 1,500 ₸ | A | Mitigate: hang JSN-SR04T 55 cm above the bottom, test at 0, 10 and 20 cm first | Jumps over 2 cm: use a wider vessel |
| R-03 | A 5 V signal damages the 3.3 V input of the ESP32 | L 10% | M | 6 h, 2,300 ₸ | 0.6 h, 230 ₸ | A | Avoid: divider on ECHO, measure the voltage before connecting | Over 3.5 V on the tester: do not connect |
| R-04 | Data is lost or duplicated on real Wi-Fi | M 20% | H | 10 h | 2.0 h | A, B | Mitigate: 720-record buffer, unique key, three outage tests | Delivery under 99%: study device log against the database |
| R-05 | Interface and API behave differently after a change | L 15% | M | 8 h | 1.2 h | B, N | Mitigate: contract tests in CI, change of contract only by all owners | CI fails: no merge |
| R-07 | A trend or model text is taken for a safety alarm | M 25% | H | 8 h | 2.0 h | N | Mitigate: advisory label, alarms only from server thresholds | A usability user confuses them: change the text |
| R-08 | A key or password is published | L 5% | H | 8 h | 0.4 h | All | Avoid: .env ignored, secret scan in CI | Scan finds a key: replace the key at once |
| R-09 | Too few people for usability tests or no operator | M 35% | M | 8 h | 2.8 h | N | Mitigate: invite 10 people, contact two organisations in week 5 | Under 5 people by 20 Jan: report as a limitation |
| R-14 | Holidays and late integration delay the final version | M 35% | H | 16 h | 5.6 h | All | Mitigate: feature freeze on 31 Jan, Could items are dropped first | Must items late by 3 days: stop PB-11 and PB-12 |
| R-15 | Budget overrun: price, delivery or a broken part | M 30% | M | 2 h, 12,000 ₸ | 0.6 h, 3,600 ₸ | A | Accept with a reserve; purchases are approved by all three | 80% of the budget is spent before calibration |
| R-16 | Archive format or terms of use do not allow publication | M 25% | M | 6 h | 1.5 h | B | Mitigate: keep the files outside the repository, publish only the script and totals | No permission by week 6: show it only locally |
| R-17 | The language model invents a number or costs too much | M 30% | M | 8 h, 5,000 ₸ | 2.4 h, 1,500 ₸ | B | Mitigate: numeric check, template text, spending cap | Any failed check: template only |
| R-18 | The live demonstration fails: network, Docker or laptop | M 20% | H | 4 h | 0.8 h | All | Mitigate: second laptop with ready images, rehearsal, backup video | A rehearsal fails: show the backup video |

Added on 25 Dec 2026: R-18. The current status of every risk is in [14, section 6](14-progress-report.md#6-risks).

Total exposure: 29.1 hours and 10,030 ₸. It is covered by the reserve of 47 hours and by the budget limit in [12](12-hardware.md#5-parts-and-prices).

## 5. Standards and national requirements

| Source | Applies? | How it is used in the project |
| --- | --- | --- |
| ISO/IEC/IEEE 29148:2018, requirements | Yes | Every requirement has an ID, source, priority, one meaning and a way to verify it (document 06). Stakeholder needs, system requirements and tests are linked in docs/06. We rewrote vague words such as “fast” as numbers. |
| ISO/IEC/IEEE 42010:2022, architecture description | Yes | Stakeholders and their concerns are named first, then views answer them: operator – use cases and states; developer – components and data; administrator – deployment. Decisions are recorded with reasons (document 05). |
| Water Code of Kazakhstan, 2025 | Partly | State monitoring of water bodies (Art. 36) is done by authorised bodies. Our prototype is a laboratory system and is not a part of it. Archive data keep their official source. |
| Personal Data Law No. 94-V | Limited | The system stores no personal data. Usability participants get codes instead of names. The three experts are named in the interview records with their consent. |
| Cybersecurity Law No. 418-V | Limited | It covers information systems in general. We apply basic measures: separate keys, no secrets in Git, trusted local network (NFR-05, NFR-10). |
| AI Law No. 230-VIII | If FR-17 is built | Users must know that a text was made by AI, so the explanation gets a visible label (NFR-12). |

The list of national requirements is proposed by the team and has to be confirmed with the supervisor.

## 6. Supervisor feedback

| Comment | Action | Where / status |
| --- | --- | --- |
| The board must be open for review | YouTrack opens without signing in | Done, 23 Dec |
| Add a circuit diagram | Wiring for two sensor types with a 3.3 V check | docs/12, done; photo after assembly |
| Consider water quality | Method and calibration steps described; card planned as FR-18 | docs/09, section 8; PB-12 |
| Support mobile screens | Layout checked at 360 px | PR #19, done |
| 24 Dec: prototype approved; buy the sensors and assemble a test stand | Moved to the top of the backlog | PB-01, weeks 5–6 |
