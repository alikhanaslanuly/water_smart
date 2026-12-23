# Simulator

Simulated device for the 25 cm laboratory vessel. Python 3.9 or newer, no packages. **All data is simulation, not measurement.**

It delivers readings by the same rules as the firmware must: `session_id` per start, increasing `seq`, buffer of 720 records, timeout 3 s, pauses of 1 to 30 s, UTC from `GET /health`.

```bash
cd iot/simulator
python simulate.py run --scenario rising --seed 1     # send one scenario in real time
python simulate.py run --scenario normal --loop       # until Ctrl+C
python simulate.py run --scenario rising --no-buffer  # one attempt per reading, for H3
python simulate.py demo                               # demo steps, next one by Enter
python simulate.py demo --auto                        # the same by timer, about 5 minutes
python simulate.py export --scenario rainstorm --seed 101 102   # CSV files into data/
python -m unittest                                    # tests
```

The address and the key come from `--api-url` and `--api-key` or from `SIM_API_URL` and `DEVICE_API_KEY`.

With Docker, while the system is running: `docker compose run --rm simulator demo`.

| Scenario | What happens |
| --- | --- |
| `normal` | Small waves around 10 cm |
| `rising` | Steady rise, crosses 15 and 20 cm |
| `rapid_rise` | Slow rise, then a fast one |
| `drain` | Falls from above 20 cm to below 14 cm |
| `noisy` | Rise with strong noise and spikes |
| `dropout` | Rise with two intervals without measurements |
| `sensor_fault` | Rise with two intervals of `sensor_ok=false` |
| `rainstorm` | Two bursts of rain; some seeds reach 20 cm, some do not |

The same scenario and seed always give the same series. `raw_level_cm` is one ping, `water_level_cm` is the median of five.

## CSV files in `data/`

Format of the stand: `ts_utc, t_ms, raw_distance_cm, raw_level_cm, sensor_ok`. File name: `run_sim_<scenario>_s<seed>.csv`. The dates are artificial. `raw_distance_cm` assumes a sensor 35 cm above the bottom.
