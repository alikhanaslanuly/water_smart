# Speaker Notes — 7-Minute Pre-Defense Script by Role (DIP-39)

Total time budget: **7:00** (420 seconds), divided across all three team members:
- **Nursultan (Frontend, UX, H2):** `0:00–1:25`, `2:25–2:50`, `4:25–5:25` (`~2 min 50 s`)
- **Bekarys (Backend, API, Demo, H3):** `1:25–2:25`, `2:50–3:45` (`~1 min 55 s`)
- **Alikhan (Hardware, Stand, H1, Plan):** `3:45–4:25`, `5:25–7:00` (`~2 min 15 s`)

*Rule: state only verified repository numbers; explicitly say "not measured yet" wherever physical or backend integration runs are still pending.*

---

### [0:00 – 0:45] Slide 1 — Problem & Goal (Nursultan, 45 s)
"Good afternoon, members of the committee. We are team SE-2409 — Alikhan, Bekarys, and Nursultan — presenting our diploma project, *Smart Drainage System*.  
The core problem we address is not just showing a water-depth number on a screen. Manual inspections detect rising water late, and naive IoT dashboards keep displaying an old 'safe' reading when Wi-Fi drops or a sensor fails, misleading the operator into thinking the site is normal.  
Our goal is to build a laboratory prototype for a 25-centimeter test vessel where the interface always answers three questions honestly: is the device online, is the sensor reading valid, and how fresh is the measurement on screen?"

### [0:45 – 1:25] Slide 2 — Solution & Honest Failure States (Nursultan, 40 s)
"To prevent false confidence, we separate three independent signals: last controller contact `last_seen_at`, last valid measurement `last_valid_at`, and the water-level state.  
After 15 seconds of silence, the UI switches to `DEVICE OFFLINE` and clearly marks the previous level as historical. If the board is online but reports an invalid sensor reading, the UI shows `SENSOR FAULT` and `NO DATA` without resetting an active alert back to `NORMAL`.  
To address 'control' in our project title safely without physical pump risks, we added **simulated pump control** under rule D-15: `ON` at `CRITICAL`, `OFF` at `NORMAL`, hold previous state in `WARNING`, and mandatory **`INHIBITED`** whenever telemetry is stale or missing."

### [1:25 – 2:25] Slide 3 — Architecture & API v1.1 Contract (Bekarys, 60 s)
"The entire system follows one shared REST contract `v1.1` and technical rules D-06 through D-16.  
Either the ESP32 or our reproducible simulator sends readings every 5 seconds with a `session_id` and monotonic `seq`, backed by a 720-record local ring buffer during Wi-Fi outages.  
On the backend, our Go service with PostgreSQL validates payloads, deduplicates retries on `(device_id, session_id, seq)`, computes water-level states at `15` and `20 cm` with `1 cm` hysteresis, and checks the 15-second offline timeout every second.  
Critically, alert states, trend ETA forecasts, and simulated pump decisions are computed **only on the server**. The React frontend performs zero alert or forecast math and polls `/api/v1/status` every 2 seconds to stay within our 5-second end-to-end latency target."

### [2:25 – 3:45] Slide 4 & Slide 5 — UI Changes & Live Demo (Nursultan 25 s -> Bekarys 55 s)
*(Nursultan, 25 s — Slide 4):*  
"On the frontend, we resolved every technical remark from Pre-Defense 1: we changed thresholds from illustrative `60/75 cm` to the actual `15/20 cm` scale on a `0–25 cm` vessel, introduced visible chart gaps on sensor faults and dropped packets, removed all hardcoded metrics from Device Status, upgraded Vite to `6.4.6` without `0.0.0.0`, enforced an explicit demo-mode flag, and verified `360 px` mobile layout, keyboard focus, and 121 automated tests."

*(Bekarys, 55 s — Slide 5, Live Demo):*  
"Let us walk through our 7-step end-to-end demo:  
1. The system starts in one command — water level is `NORMAL` with a live `last_valid_at` timestamp.  
2. As water rises, it crosses `WARNING (15 cm)` and `CRITICAL (20 cm)`, recording one event per transition.  
3. While rising toward critical, the dashboard shows the server-computed ETA (or an explicit reason when unavailable).  
4. At `CRITICAL`, the simulated pump card switches to `ON`.  
5. We drop Wi-Fi — after 15 seconds the UI reports `DEVICE OFFLINE` and sets the pump to `INHIBITED`.  
6. We restore Wi-Fi — buffered packets flush without duplicates and fill the history gap.  
7. Finally, we disconnect the sensor while the board remains online — connectivity stays `Online`, while the level state transitions to `NO DATA / SENSOR FAULT`."

### [3:45 – 4:25] Slide 6 — Sensor & 25 cm Test Stand (Alikhan, 40 s)
"I am responsible for the hardware layer and test stand. We compared three ultrasonic sensors by blind zone, power supply, and `3.3 V` compatibility with ESP32. For the first stand we use `JSN-SR04T` with a voltage divider on `ECHO`, because it is in local stock. `A02YYUW` has a smaller blind zone, 3 centimeters, but delivery takes 20 to 40 working days, so it is a later upgrade.  
Water level is computed as calibrated mounting height minus measured air gap, and all stand runs are saved in a shared CSV format `data/stand/run_01.csv`. At this stage, physical calibration runs and sensor MAE are **not measured yet** — they are our next immediate hardware step. The firmware compiles and its logic passed three simulated 2-minute outages; the run on a real board is still ahead."

### [4:25 – 5:25] Slide 7 & Slide 8 — Experimental Results & Feedback Closure (Nursultan, 60 s)
"We apply strict scientific reporting: we present only numbers backed by saved repository files and explicitly mark anything not yet measured.  
Physical filter evaluation H1 is **not measured yet**: the scripts are ready, we wait for the sensor. The H3 delivery pilot in simulation is done: with **30%** packet loss and with a 2-minute outage the buffer delivered **100%** of readings with zero duplicates; without the buffer it was **86.8%** and **75%**.  
Our **H2 early-warning pilot on simulation data** is complete and reproducible in one command (`experiments/h2_early_warning/`): we locked a 60-second forecast horizon before running, tuned linear trend and Holt smoothing on 8 training recordings, and evaluated on 10 disjoint test recordings.  
On this simulation pilot, the simple `15 cm` threshold achieved **67.0 s** mean lead time with **20%** false alarms and **0%** misses; linear trend and Holt gave **69.0 s** and **71.0 s** lead time, but doubled false alarms to **40%**. Our honest takeaway is that the `15 cm` threshold is not worse than trend methods, so ETA forecasting remains an advisory indicator.  
We also added GitHub Actions CI, verified `360 px` and WCAG 2.2 AA contrast (52 pairs), and prepared a concise outreach letter and 8 open questions for our drainage operator interview after January 5."

### [5:25 – 7:00] Slide 9, Slide 10 & Slide 11 — Limitations, Contributions & Plan (Alikhan, 95 s)
"Briefly on boundaries: our prototype targets a 25-centimeter laboratory vessel over local Wi-Fi. We do not claim field-ready municipal durability, we do not actuate a real pump, and water-quality sensors (pH, turbidity, TDS) are documented only as a future-stage methodology.  
Team ownership is cleanly separated in git and YouTrack: Alikhan owns hardware, the physical stand, H1, and the evidence log; Bekarys owns OpenAPI, Go API, PostgreSQL, the simulator, Docker Compose, and H3; Nursultan owns the frontend, `360 px` mobile layout, accessibility, CI, the H2 pilot, operator interviews, and slides.  
Our roadmap to the February 2027 final defense:  
- by January 15 — firmware validation and 50 physical calibration points for H1;  
- by January 31 — full H2 evaluation on physical `data/stand/` runs and full H3 packet-loss and outage matrix;  
- by February 10 — full E2E suite and real VT-13 end-to-end latency measurement;  
- by February 25 — 5–8 usability sessions with SUS scoring, an interview with a practicing drainage operator, and written confirmations for October expert records E-01 through E-03.  
Thank you for your attention — we are ready for your questions."
