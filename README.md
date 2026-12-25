# Smart Drainage System

**IoT-based water-level monitoring and control prototype** — diploma project, Astana IT University, School of Software Engineering, group SE-2409.

A laboratory-scale prototype in which a water-level sensor (ESP32, or a reproducible simulator) sends telemetry over local Wi-Fi to a Go REST service with PostgreSQL storage, and an operator dashboard (React + TypeScript) shows whether a reading is **valid, recent and from an available device**.

## Problem, users, expected outcomes

- **Problem.** Where drainage channels or small reservoirs are checked only by occasional visual inspection, a threshold crossing may be noticed late, and a dashboard can show a stale but plausible number after contact is lost.
- **Users.** Drainage-maintenance operators and system administrators (threshold configuration).
- **Expected outcomes.** Versioned telemetry contract, simulator and ESP32 node specification, Go API with PostgreSQL model, five-view dashboard, test plan with measurable acceptance criteria, traceability from requirements to tests.

## Team

| Member | Responsibility |
| --- | --- |
| Amanzholov Alikhan | IoT and hardware, verification |
| Kenzhebek Bekarys | Backend and architecture |
| Mukhidinov Nursultan | Frontend and UX, stakeholder materials |
| Shyryn Tutkyshbayeva | Supervisor |

## Scope and current status (December 2026)

| Area | Status |
| --- | --- |
| Analysis and design documents (`docs/`) | Done for Pre-Defense 1, contract part updated in December |
| REST contract v1.1 (`api/openapi.yaml`) | Done |
| Go API with PostgreSQL (`backend/`) | Implemented; VT-03, VT-04 and VT-05 run on PostgreSQL |
| Simulator (`iot/simulator/`) | Implemented; eight scenarios, demo script, CSV export |
| Docker Compose | Database, API, interface; simulator as a separate profile |
| Simulated pump | Implemented in the API; a physical pump is out of scope |
| Frontend (`frontend/`) | Five views; the state of the API connection is described in [frontend/README.md](frontend/README.md) |
| H3 delivery pilot (`experiments/h3_delivery/`) | Pilot on simulated devices |
| ESP32 firmware (`iot/firmware/`) | Compiles, logic tested on a computer against the real API; **not yet run on a board** |
| Sensor and wiring | JSN-SR04T for the first stand, A02YYUW as an upgrade; drawings ready, not yet bought |
| Stand recordings, calibration, H1 (`data/stand/`, `experiments/h1_filters/`) | Scripts ready, **not measured** |
| Field tests | Not part of this version |

Out of scope: certified early-warning operation, flood prevention in real infrastructure, unsupervised pump control, production-grade security, city-wide coverage.

## Technologies

Go (net/http, chi) · PostgreSQL · HTTP REST/JSON (OpenAPI) · ESP32 with an ultrasonic sensor (JSN-SR04T for the first stand, A02YYUW as an upgrade) · React + TypeScript (Vite) · Docker Compose. Alternatives and reasons: [docs/05-technology-comparison.md](docs/05-technology-comparison.md).

## Documentation

| # | Document |
| --- | --- |
| 01 | [Project proposal](docs/01-project-proposal.md) |
| 02 | [Evidence of relevance](docs/02-evidence-of-relevance.md) · [interview records](docs/evidence/interview-records-2026-10-21.md) |
| 03 | [Literature review](docs/03-literature-review.md) |
| 04 | [Existing system comparison](docs/04-existing-system-comparison.md) |
| 05 | [Technology comparison and decisions](docs/05-technology-comparison.md) |
| 06 | [Requirements specification](docs/06-requirements-specification.md) |
| 07 | [Architecture and diagrams](docs/07-architecture-and-diagrams.md) |
| 08 | [UX and prototype](docs/08-ux-prototype.md) |
| 09 | [Verification and evaluation plan](docs/09-verification-and-evaluation-plan.md) |
| 10 | [Project management and risks](docs/10-project-management-and-risks.md) |
| 11 | [Usability and accessibility study plan](docs/11-usability-study.md) |
| 12 | [Operator interview and evidence audit](docs/12-operator-interview-and-evidence-audit.md) |
| 13 | [Project plan: effort, sprints, risks, supervisor feedback](docs/13-project-plan.md) |
| 14 | [Progress report: core scenario, tests, burndown, variance](docs/14-progress-report.md) |
| — | [AI usage log](docs/ai_usage_log.md) |
| — | [Evidence log: tasks, pull requests, commits](docs/11-evidence-log.md) |
| — | [Hardware: sensor, wiring, geometry, prices](docs/12-hardware.md) |

## Project links

- YouTrack: `https://siitwura.youtrack.cloud/`
- Submission tags: `pre-defense-1` (24 Oct 2026), `prob-period-1`

## Run

Docker with Compose 2.23.1 or newer is needed (any current Docker Desktop).

```bash
docker compose up --build
```

| Address | What it is |
| --- | --- |
| http://localhost:5173 | Interface |
| http://localhost:8080/health | API |

A phone in the same network opens `http://<computer address>:5173`. An ESP32 sends to `http://<computer address>:8080`.

**Simulated device instead of the ESP32:**

```bash
docker compose --profile simulator up --build   # everything plus a device with a normal level
docker compose run --rm simulator demo          # or, in a second terminal: demo steps, next one by Enter
```

Run only one of them at a time: both use the device `esp32-001`.

**Stop:** `docker compose down`. Add `-v` to delete the stored measurements as well.

The default keys are placeholders for a local demonstration. To change them, copy `.env.example` to `.env`. If port 8080 or 5173 is busy, set `API_PORT` or `WEB_PORT`.

**Interface only, for frontend development:**

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173, mock data unless VITE_API_BASE_URL is set
npm test           # contract, freshness, contrast and accessibility tests
```

**Tests and details:** [backend/README.md](backend/README.md), [iot/simulator/README.md](iot/simulator/README.md), [iot/firmware/README.md](iot/firmware/README.md), [experiments/h1_filters/README.md](experiments/h1_filters/README.md), [experiments/h3_delivery/README.md](experiments/h3_delivery/README.md), [experiments/archive_baseline/README.md](experiments/archive_baseline/README.md), [frontend/README.md](frontend/README.md).

## Workflow

Tasks are tracked in YouTrack (DIP-n). Branch `DIP-n-short-name`, commit `DIP-n: message`, changes to `main` only through a reviewed pull request. Secrets are never committed; use `.env.example` as a template.
