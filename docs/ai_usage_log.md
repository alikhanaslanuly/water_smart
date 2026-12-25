# AI Usage Log — PA2 (Smart Drainage System)

**Course:** Capstone Project (CP 2026), 6B06102 Software Engineering  
**Group / Supervisor:** SE-2409, School of Software Engineering, Astana IT University / Shyryn Tutkyshbayeva  
**Project:** Smart Drainage System Based on IoT Technologies for Water Level Monitoring and Control  
**Milestone / Tag:** PA2 (`git tag pa2`)  
**Repository:** [water_smart](https://github.com/alikhanaslanuly/water_smart)  
**Task Board:** [YouTrack Board](https://siitwura.youtrack.cloud/agiles/204-3/current)  
**Last Updated:** December 25, 2026  

---

## 1. AI Tool Used

| Parameter | Details |
| :--- | :--- |
| **Tool / Model** | Claude (Anthropic) |
| **Primary Role** | Assistant for documentation, calculations, testing checks, and draft code/design proposals |
| **Scope Compliance** | Aligned with Republic of Kazakhstan Law No. 230-VIII "On Artificial Intelligence" (AI-generated explanations in FR-17 will be explicitly labelled per NFR-12). |

---

## 2. Summary of AI Contributions (from Section 12: AI Use Statement)

- **Documentation:** Structuring and drafting the English text, tables, PlantUML diagrams (`docs/diagrams/arch-*.puml`), and the evidence log (`docs/11-evidence-log.md`).
- **Analysis:** Calculating three-point PERT estimates ($E = (O + 4M + P) / 6$, $SD = (P - O) / 6$) in Table 8.1, quantitative risk exposure in Table 9.1, and summarising the Kazhydromet archive data (1,403 readings, Esil River at Priishimskoye).
- **Checking & Verification:** Running the automated tests (210 passing tests across UI, Go/PostgreSQL, firmware logic, and Python) and simulation scenarios of the proof of concept; checking links and references; comparing the report against PA2 grading criteria.
- **Development Support:** Drafting the ESP32 firmware logic, hardware description/wiring documentation (`docs/12`), experiment scripts (H1, H2, H3) and their CI checks, and proposing Architecture Decision Records (ADRs in Section 4).

---

## 3. Detailed AI Activity Log by Area

| ID | Date / Sprint | Area / Deliverable | AI-Assisted Task | Team Owner | Human Review & Verification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **AI-01** | Week 4 (21–27 Dec 2026) | Documentation & SRS (Sec. 1, 2) | Structuring functional (`FR-01`–`FR-18`) and non-functional (`NFR-01`–`NFR-12`) requirements, aligning with ISO/IEC/IEEE 29148:2018 and MoSCoW priorities. | Bekarys (B), Alikhan (A), Nursultan (N) | Verified against expert interviews (PA1 Table 2.1), supervisor remarks, and `docs/06`. |
| **AI-02** | Week 4 (21–27 Dec 2026) | Architecture & Diagrams (Sec. 3, 4) | Drafting PlantUML diagrams (Context, Use Cases, Components, Deployment, State Machine, Sequence, ERD) and ADR proposals (`ADR-02`, `ADR-03`, `ADR-06`–`ADR-08`). | Bekarys (B) | Reviewed against ISO/IEC/IEEE 42010:2022; exported to `docs/assets`. |
| **AI-03** | Week 4 (21–27 Dec 2026) | Firmware & Hardware (Sec. 4, 9, 10) | Drafts of ESP32 firmware logic (median-of-5 filter, 720-record buffer), hardware description, and wiring documentation for JSN-SR04T / A02YYUW with 3.3 V divider check. | Alikhan (A) | Verified via host-based firmware logic tests (22 passing, 103/103 readings stored once in 3 simulated 2-min outages). Physical board pending (`PB-01`, `PB-02`). |
| **AI-04** | Week 4 (21–27 Dec 2026) | Experiments & CI (Sec. 5, 7) | Drafting experiment scripts (`h1`, `h2`, `h3_delivery`, `archive_baseline`), CI workflow checks, and running PoC simulation scenarios. | Alikhan (A), Bekarys (B), Nursultan (N) | All 210 automated tests verified passing in CI (6 jobs). Simulation results explicitly labelled as *simulation*. |
| **AI-05** | Week 4 (21–27 Dec 2026) | Effort & Risk Analysis (Sec. 8, 9) | Computing PERT estimates (169 h total, 47 h reserve) and expected risk losses (28.3 h, 10,030 ₸) from team-provided inputs. | Alikhan (A), Bekarys (B), Nursultan (N) | Team reviewed input O/M/P values, probabilities, and budget figures (Kaspi.kz, Ampermarket.kz, DFRobot). |
| **AI-06** | Week 4 (21–27 Dec 2026) | Archive Data Analysis (Sec. 7) | Summarising Kazhydromet Esil River archive (1,403 rows, Jan 2025 – Dec 2026; 194 cm rise on 28 Mar 2026) and baseline comparison (1.4 cm vs. 2.0 cm linear trend). | Bekarys (B), Nursultan (N) | Verified against `experiments/archive_baseline` output; raw archive kept outside repository per R-16. |
| **AI-07** | Week 4 (21–27 Dec 2026) | Evidence & Quality Check (Sec. 10, 12, Refs) | Drafting `docs/11-evidence-log.md`, verifying URLs/references [1]–[18], and checking the PA2 report against rubric criteria. | All | All 40 pull requests and 45 YouTrack cards cross-checked by team members before tagging `pa2`. |
| **AI-08** | Week 4 (25 Dec 2026) | Progress report (`docs/14`) and slides | Drafting the progress report, estimating the effort of the finished work afterwards, calculating SV, SPI, velocity and forecast from the sprint plan, board and repository, drawing the burndown charts, running the 210 tests and the core scenario. | All | To be reviewed by the team in the pull request. |

---

## 4. Team Responsibility & Integrity Statement

1. **Human-in-the-Loop:** All report text, calculations, links, and verification summaries were reviewed and confirmed by the team before submission.
2. **No Fabricated Data:** No hardware accuracy measurements are claimed; physical sensor experiments (`PB-01`–`PB-03`) remain pending, and current results are marked as *simulation*.
3. **Safety Boundary (FR-17 / NFR-12):** For the planned LLM explanation feature (`PB-11`), the model will only explain server-computed facts, will have no access to alarm or pump logic, and its output will carry a visible AI-generated label.

---

## 5. Key Prompts

Summarised in English; the original requests were in Russian.

| Related entry | Request |
| :--- | :--- |
| AI-01, AI-02, AI-05 | Draft the PA2 report against all criteria using the project files, PA1 and team data; check calculations and structure. |
| AI-03, AI-04 | Prepare drafts of the firmware, hardware description and experiment scripts by the task plan; run the simulation and tests. |
| AI-06 | Summarise the collected archive data and check the baseline comparison numbers. |
| AI-07 | Check correctness of the source links and references and verify consistency with the evidence log. |
| AI-07 | Verify the part prices and links listed in the budget table against local shop pages. |
| AI-08 | Prepare the midterm progress report from the work already done, check it against all criteria twice and fix the gaps. |
