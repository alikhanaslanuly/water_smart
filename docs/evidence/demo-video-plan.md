# Plan of the backup video (DIP-30)

The video is played if the network or the board fails at the defense. Length: about 5 minutes. Record on 26 December after the code freeze.

**Before recording**

- `main` is clean, the system is started by `docker compose up --build`, the browser is at 100 % zoom.
- Notifications are off. No Wi-Fi password, key or `secrets.h` is visible.
- Without the sensor the slide and the voice say **"simulated level"**. With `esp32_fake` the level goes from 8 to 22 cm in 4 minutes, so steps 1 to 4 follow by themselves. Without a board use `docker compose run --rm simulator demo`.
- Two pictures at once: the screen and the phone camera on the board or the vessel.

| # | What to do | What must be visible | Time |
| --- | --- | --- | --- |
| 1 | Show the start command and the dashboard | NORMAL, level, time of the last valid reading | 0:40 |
| 2 | Water rises | WARNING at 15 cm, CRITICAL at 20 cm, one event for each in the log | 1:20 |
| 3 | Between 15 and 20 cm open the forecast | Estimated time to CRITICAL | in step 2 |
| 4 | CRITICAL is reached | Simulated pump ON | 0:20 |
| 5 | Turn off the Wi-Fi access point | After 15 s OFFLINE, the old level is marked as last known, pump INHIBITED | 0:40 |
| 6 | Turn Wi-Fi on | ONLINE, the gap in the chart is filled, no duplicates | 0:40 |
| 7 | Disconnect the sensor (`esp32_fake`: hold BOOT) for 20 s | Device ONLINE, level NO_DATA | 0:40 |

The computer with the browser must stay connected in step 5: use a cable, or open the interface on the computer that runs Docker.

**After recording:** watch it once in full. Put the file in the shared folder of the team, not in git, and add the link to [11-evidence-log.md](../11-evidence-log.md). Copy it to two laptops and a USB stick.
