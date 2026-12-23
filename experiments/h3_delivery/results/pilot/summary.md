# H3 (committee): delivery during loss and outages (simulation)

Started 2026-12-22 18:27 UTC. Simulated devices, interval 5 s, runs of 480 s, seed 1. Loss is the share of failed exchanges, half of them lose the response after the API has stored the packet.

| Loss, % | Outage, s | Mode | Runs | Generated | Stored | Delivery, % (min of runs) | Duplicates in DB | Repeats absorbed | Delay median / p95 / max, s | Recovery max, s |
| ---: | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: | --- | ---: |
| 0 | 0 | buffer | 3 | 288 | 288 | 100.0 (100.0) | 0 | 0 | 0.01 / 0.04 / 0.19 | n/a |
| 0 | 0 | no_buffer | 3 | 288 | 288 | 100.0 (100.0) | 0 | 0 | -0.02 / 0.01 / 0.17 | n/a |
| 30 | 0 | buffer | 3 | 288 | 288 | 100.0 (100.0) | 0 | 46 | 0.02 / 14.24 / 25.71 | n/a |
| 30 | 0 | no_buffer | 3 | 288 | 250 | 86.8 (86.5) | 0 | 0 | -0.00 / 0.01 / 0.15 | n/a |
| 0 | 120 | buffer | 3 | 288 | 288 | 100.0 (100.0) | 0 | 0 | 0.02 / 118.14 / 143.53 | 23.8 |
| 0 | 120 | no_buffer | 3 | 288 | 216 | 75.0 (75.0) | 0 | 0 | -0.01 / -0.01 / 0.11 | n/a |

Delay is `received_at - measured_at`; it includes the time in the buffer. It does not include the interface.
Values slightly below zero are the error of the clock synchronisation at the start of a run (tens of milliseconds).
Without the buffer half of the failed exchanges still deliver the packet, because only the response is lost.
Repeats absorbed: packets whose last answer was `duplicate: true`.
Recovery: time from the end of the outage until all packets measured before it ended are delivered.

Raw data: `sent_packets.csv`, `stored_in_db.csv`, `runs.csv`, `config.json`.
