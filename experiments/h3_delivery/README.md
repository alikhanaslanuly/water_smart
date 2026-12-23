# H3 (committee): delivery during loss and outages

**Question:** does the buffer keep the data when packets are lost or the network is down?

Every run is a separate simulated device with its own proxy (`lossy_proxy.py`). The proxy has a fixed seed and loses requests and responses in equal parts. A lost response means that the API has stored the packet but the device sends it again, so it tests deduplication. During an outage nothing passes. After the runs the list of generated `(session_id, seq)` pairs is compared with the rows in PostgreSQL.

Two modes are compared: `buffer` (buffer and retries) and `no_buffer` (one attempt per reading).

**Targets:** delivery of at least 99 % after recovery, 0 duplicates in the database.

## Run

Use a separate copy of the system, so that test devices do not appear in the dashboard of the demo:

```bash
API_PORT=8090 docker compose -p water_h3 up -d --build db api
python experiments/h3_delivery/run_h3.py --api-url http://localhost:8090 \
  --psql "docker compose -p water_h3 exec -T db psql -U drainage -d drainage"
docker compose -p water_h3 down -v     # deletes only the data of this test copy
```

The pilot takes about 8 minutes: loss 0 and 30 %, one outage of 2 minutes, 3 repeats per condition and mode, all in parallel.

All conditions of the committee (after 5 January, 15 to 25 minutes, 160 parallel devices):

```bash
python experiments/h3_delivery/run_h3.py --loss 0 10 30 50 --outage 30 60 120 300 --repeats 10 \
  --duration 900 --grace 600 --out experiments/h3_delivery/results/full \
  --api-url http://localhost:8090 --psql "docker compose -p water_h3 exec -T db psql -U drainage -d drainage"
```

Tests: `cd experiments/h3_delivery && python -m unittest`.

## Files in `results/<name>/`

| File | Content |
| --- | --- |
| `summary.md` | Table for the report |
| `runs.csv` | One row per run |
| `sent_packets.csv` | Every generated packet, number of attempts and last result |
| `stored_in_db.csv` | Rows from PostgreSQL |
| `config.json` | Parameters and seed |

## Limits

- Simulated devices on one computer, not an ESP32 on Wi-Fi. The real board is checked separately: Wi-Fi off for 2 minutes, three times.
- The seed fixes which exchanges are lost, but not the exact timing, so delays differ slightly between runs.
- The delay ends at the server and does not include the interface. VT-13 measures the full path.
