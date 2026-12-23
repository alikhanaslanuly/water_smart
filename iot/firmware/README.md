# ESP32 firmware (DIP-20)

Measures the water level every 5 s and sends it to `POST /api/v1/measurements` by contract v1.1. Wiring and geometry: [docs/12-hardware.md](../../docs/12-hardware.md).

**Checked so far:** all five targets compile, 22 tests of the logic pass, and the same logic compiled for a computer delivered every reading to the real API with PostgreSQL after three outages of 2 minutes ([result](host/results/outage-120s.json), simulation). **Not checked yet: work on a real ESP32 and with a real sensor.**

## Start

1. Install the PlatformIO extension in VS Code and open the folder `iot/firmware`.
2. Copy `include/secrets.example.h` to `include/secrets.h`. Enter the Wi-Fi name, the password and the address of the computer that runs Docker, for example `http://192.168.0.10:8080`. `localhost` does not work from the board. The ESP32 needs a 2.4 GHz network.
3. Start the system in the root of the repository: `docker compose up --build`. Do not start the simulator at the same time: it uses the same device `esp32-001`.
4. Upload the firmware and open the serial monitor:

```bash
pio run -e esp32_fake -t upload -t monitor
```

If the board does not start uploading, hold BOOT until the upload begins. If the board says `failed attempts`, check from a phone in the same Wi-Fi that `http://<computer address>:8080/health` opens; Windows Firewall often blocks it.

| Target | For what |
| --- | --- |
| `esp32_fake` | Board without a sensor, **simulated level** 8 to 22 cm. Holding BOOT imitates a disconnected sensor |
| `esp32_uart` | A02YYUW, A01NYUB |
| `esp32_trig_echo` | JSN-SR04T V3.0 |
| `stand_logger_uart`, `stand_logger_trig_echo` | Raw pings to USB for the stand, no Wi-Fi, see [data/stand](../../data/stand/README.md) |

After the sensor is fixed, set `ref_height_cm` in `include/config.h`.

## How it works

| Step | Rule |
| --- | --- |
| Measuring task, every 5 s | 5 pings, range check, median (FR-12). Fewer than 3 good pings: `sensor_ok: false` and no level |
| Buffer | 720 readings, one hour. When it is full, the oldest is dropped and counted (D-11) |
| Sending task | Oldest first. Runs separately, so measuring continues while the network is down |
| Time | Readings keep uptime and get UTC before sending. NTP, or `server_time` from `/health` without internet (D-06) |
| 201 or 200 | Delivered, removed from the buffer. 200 means the first attempt had arrived (D-07) |
| Network error, 429, 5xx | Again after 1 to 30 s with jitter (D-10). A return of Wi-Fi starts sending at once |
| 400 | Packet skipped, the time is taken again from the server |
| 401 | Sending stops, the buffer is kept |
| Other codes, for example 404 | Repeated like a network error, so a wrong address does not destroy data |

`session_id` is random at every start, `seq` grows from 1 (D-02).

```text
lib/telemetry_core/   filter, buffer, clock, JSON, retries; no hardware, tested on a computer
src/                  Wi-Fi, HTTP, tasks, sensor drivers, stand logger
host/                 the same logic on Linux with a simulated sensor
test/                 tests, tools/ scripts for the stand and the delivery check
```

## Tests

```bash
pio test -e native                             # needs gcc
cd tools && python -m unittest                 # scripts
```

Windows without gcc, PowerShell, from `iot/firmware`:

```powershell
docker run --rm -v "${PWD}:/w" -w /w python:3.13 sh -c "pip install -q platformio && pio test -e native"
```

## Outage of 2 minutes on the real board, three times

1. Upload `esp32_fake`, or the target of the real sensor. Write down `session` from the first line of the monitor.
2. Wait a minute. Turn the Wi-Fi access point off for 2 minutes. The monitor shows a growing `buffer`.
3. Turn it on and wait for `buffer 0` or `buffer 1`. Repeat steps 2 and 3 two more times without restarting the board.
4. Write down a `seq` that was printed more than 10 s ago and check:

```bash
python tools/check_delivery.py board --session <session> --last-seq <seq>
```

`PASS` means that every pair `(session_id, seq)` is in the database exactly once. Save the output and the monitor log as evidence for DIP-20 and DIP-25.

The same without a board, Linux or WSL:

```bash
g++ -std=gnu++17 -O1 -pthread -I lib/telemetry_core/src host/host_device.cpp lib/telemetry_core/src/*.cpp -o host_device
python3 tools/check_delivery.py host --binary ./host_device --outage 120 --repeats 3
```

## Known limits

- The buffer is in RAM. **A restart or a power loss deletes readings that were not sent.** Flash storage was not added: it wears out and is not required.
- An outage longer than one hour loses the oldest readings. The number is printed as `dropped`.
- HTTP without encryption, for a trusted local network only (NFR-10).
- The clock is corrected from the server only at the start and after a 400. Without NTP it may drift by a few seconds a day.
