# 12. Hardware: Sensor, Wiring and Geometry of the Stand (DIP-31)

Status on 24 Dec 2026: **sensor compared and recommended, not yet bought or measured.** Values in the tables come from the manufacturer or seller pages linked below. Everything that needs the real part is marked *not measured*.

## 1. Choice of the sensor

| | **A02YYUW** | JSN-SR04T V3.0 | A01NYUB |
| --- | --- | --- | --- |
| Blind zone | **3 cm** [H1] | about 23 cm [H4]; another sheet says 20 to 21 cm [H5] | 28 cm [H2] |
| Range | 3 to 450 cm [H1] | up to 600 cm [H4] | 28 to 750 cm [H2] |
| Beam angle | 60° [H1] | 75° [H4], [H5] | 40° or 55°, depends on the horn [H3] |
| Supply | 3.3 to 5 V, up to 8 mA [H1] | 3.0 to 5.5 V, 5 V recommended [H4] | 3.3 to 5 V, up to 15 mA [H2] |
| Interface | UART, 9600 baud | trigger/echo, or UART after a change on the board | UART, 9600 baud |
| Signal level at the ESP32 | 3.3 V when supplied with 3.3 V, *check by measurement* | 5 V when supplied with 5 V, **divider needed** | 3.3 V when supplied with 3.3 V, *check by measurement* |
| Protection | IP67 [H1] | only the probe is waterproof, the board is not [H4] | IP67 [H2] |
| Stated accuracy | not on the page, *check* | not on the page, *check* | ±1 cm [H3] |
| Price and stock, 25 Dec 2026 | US$15.90, not found in Kazakhstan, by mail 20 to 40 working days [P3] | 3,433 to 4,497 ₸, in stock [P1], [P2]; check the version | *not checked* |

HC-SR04 is not considered: it is not waterproof.

**Recommendation: A02YYUW.** The blind zone decides. The vessel is only 25 cm deep, and with a blind zone of 3 cm the sensor hangs 35 cm above the bottom. The other two need 55 and 60 cm and therefore a wider vessel. It also works from 3.3 V, so no voltage divider is needed.

**It is not in stock** in the shops of Kazakhstan that we checked on 25 Dec 2026. Mail from the maker takes 20 to 40 working days, so the first stand uses JSN-SR04T and A02YYUW is an optional upgrade. **For the first stand** take JSN-SR04T, 55 cm above the bottom, with the divider on ECHO. The firmware supports all three, only the build target, the wiring and the geometry change. ADR-06 in [05](05-technology-comparison.md) becomes final when the part is bought.

## 2. Geometry of the stand

`level = reference height − measured distance`. The reference height is the distance from the face of the sensor to the bottom.

- **Height:** highest level 25 cm + blind zone + 7 cm of reserve, rounded.
- **Width:** the beam is treated as a full cone, `radius at the bottom = height × tan(angle / 2)`. This is the worst case. Walls inside the cone may return a false echo.

| | A02YYUW | JSN-SR04T V3.0 | A01NYUB |
| --- | ---: | ---: | ---: |
| Sensor above the bottom, cm | 35 | 55 | 60 |
| Distance at 25 cm of water, cm | 10 | 30 | 35 |
| Reserve over the blind zone, cm | 7 | 7 | 7 |
| Radius of the beam at the bottom, cm | 20.2 | 42.2 | 21.8 (40°) or 31.2 (55°) |
| Vessel width without walls in the cone, cm | 41 | 85 | 44 or 63 |

A narrower vessel may still work, because the energy is highest near the axis. Check it: with an empty vessel and with 10 and 20 cm of water the readings must not jump to a constant wrong value. Record the real width with the results.

**How to find the reference height**

1. Fix the sensor. Its face must be parallel to the bottom and nothing may hang in the beam.
2. With the empty vessel measure the distance from the face to the bottom with a ruler.
3. Run the stand logger for one minute on the empty vessel and take the median distance.
4. If the two differ by more than 1 cm, look for a tilted sensor or an echo from the wall.
5. Use the median from step 3 as `ref_height_cm` in `include/config.h`, in `runs.csv` and in `--ref-height`. Do it **before** the calibration. Do not adjust it afterwards to improve the result.

## 3. Wiring

The same ESP32 pins are used for every sensor. GPIO25 and GPIO26 are not strapping pins (those are GPIO0, 2, 5, 12, 15) and can be inputs and outputs. GPIO16 and GPIO17 are avoided, because modules with PSRAM use them [H6].

### Main variant: A02YYUW or A01NYUB

![Wiring of the UART sensor](assets/wiring-uart.png)

| Sensor pin | ESP32 pin |
| --- | --- |
| VCC | 3V3 |
| GND | GND |
| TX | GPIO26 |
| RX | GND |

RX selects the output: low gives a value for every ping, high or not connected gives values smoothed inside the sensor [H7]. It is connected to GND, because H1 compares filters and needs unsmoothed readings.

The order of the wire colours differs between sellers. Follow the labels or the sheet of the bought part, not a picture from the internet.

### Spare variant: JSN-SR04T V3.0

![Wiring of the trigger/echo sensor](assets/wiring-trig-echo.png)

| Sensor pin | ESP32 pin |
| --- | --- |
| 5V | 5V (VIN) |
| GND | GND |
| TRIG | GPIO25 |
| ECHO | through the divider to GPIO26 |

**Divider:** R1 = 10 kΩ from ECHO to GPIO26, R2 = 18 kΩ from GPIO26 to GND, both 5 % or better.

| Case | Voltage at GPIO26 | Limit |
| --- | ---: | --- |
| 5.0 V, nominal resistors | 5.0 × 18 / 28 = **3.21 V** | |
| Highest: 5.25 V, R1 −5 %, R2 +5 % | 3.49 V | below 3.6 V, the absolute maximum [H6] |
| Lowest: 4.75 V, R1 +5 %, R2 −5 % | 2.94 V | above 2.48 V (0.75 × 3.3 V), the level read as high [H6] |

A pair of 10 and 20 kΩ gives 3.33 V, but up to 3.61 V in the worst case with 5 % parts. Use it only with 1 % resistors.

TRIG is driven with 3.3 V. The seller describes the module as compatible with 3.3 V logic and at the same time advises level shifting when it runs from 5 V [H4]. If there are no readings, this is the first thing to check.

Editable source of both drawings: [`diagrams/wiring.py`](diagrams/wiring.py), exports in SVG and PNG in `assets/`.

## 4. Check before the sensor is connected to the ESP32

This answers the committee remark about 3.3 V logic. **Do it with the sensor output disconnected from the ESP32.**

1. Unplug USB. Connect only VCC and GND of the sensor, as in the drawing. For JSN-SR04T also connect the divider, but not its middle point to GPIO26.
2. Plug in USB. Measure the supply at the sensor.
3. Measure the signal against GND: TX for the UART models; for JSN-SR04T the middle point of the divider. TX is high between frames, so a multimeter shows slightly less than the real high level. ECHO is low at rest and its pulses are too short for a multimeter: for the divider apply the 5 V pin to R1 instead of ECHO and measure the middle point.
4. Continue only if the value is **not higher than 3.5 V**.
5. Unplug USB, connect the signal wire, plug in again.

| Quantity | Expected | Measured | Date, photo |
| --- | --- | --- | --- |
| Supply of the sensor | 3.2 to 3.4 V, or 4.75 to 5.25 V for JSN-SR04T | *not measured* | |
| Signal at the point that goes to GPIO26 | up to 3.4 V | *not measured* | |
| Distance to the empty bottom by ruler | | *not measured* | |
| Distance to the empty bottom by the sensor, median | | *not measured* | |

**Safety:** electronics stay above the water and beside the vessel. Power comes only from USB. Wires are changed only with USB unplugged.

## 5. Parts and prices

| Part | Quantity | Note |
| --- | ---: | --- |
| ESP32 DevKit with ESP32-WROOM-32 | 1 | USB cable that carries data |
| JSN-SR04T for the first stand; A02YYUW later if it is bought | 1 | |
| Resistors 10 kΩ and 18 kΩ | 1 each | only for JSN-SR04T |
| Breadboard and wires | 1 set | |
| Vessel at least 25 cm deep, width from section 2 | 1 | smooth walls |
| Ruler, 30 cm or longer | 1 | fixed inside the vessel, zero at the bottom |
| Holder for the sensor | 1 | must not move between runs |

**Prices, 25 Dec 2026.** They change every day, check them before buying. Delivery inside Kazakhstan is not included.

| Item | Price, ₸ | Source |
| --- | ---: | --- |
| ESP32 board, WROOM-32, USB Type-C | 2,300 | [P1] |
| JSN-SR04T, waterproof probe | 4,497 | [P1]; 3,433 at [P2] |
| Breadboard 900, wire set 750, ten female-male wires 175, ten resistors 200 | 2,025 | [P4] |
| Power supply 5 V, 2 A | 1,600 | [P4] |
| DS18B20, sealed | 1,500 | [P4], upper price |
| Vessel, ruler, holder | 5,000 | estimate |
| **First stand** | **16,922** | |
| Optional: A02YYUW, US$15.90 at 459.23 ₸/US$ | 7,302 | [P3] |
| Optional: its delivery | 5,000 | estimate |
| Optional: language model API (FR-17) | 5,000 | cap set by the team |
| **All items** | **34,224** | |
| **Limit with the risk reserve of 10,030 ₸** ([13](13-project-plan.md#4-risks-in-numbers)) | **44,254** | |

The final list with receipts replaces this table after the purchase. It is also the evidence for H-06 in [02](02-evidence-of-relevance.md#4-hypotheses-to-be-validated).

## 6. Limits

- A laboratory vessel with clean calm water. Foam, waves, rain on the surface, dirt and frost are not tested.
- The sound speed depends on temperature, about 0.18 % per °C. At 30 cm this is 0.5 mm per 1 °C. The UART models calculate the distance themselves; it is not documented on the pages used here whether they correct for temperature. Write the air temperature into `runs.csv`.
- Water-quality sensors (section 9.5 of the report) are not part of this version.

## Sources

Read on 23 Dec 2026.

- [H1] DFRobot, A02YYUW (SEN0311): https://wiki.dfrobot.com/SEN0311/
- [H2] DFRobot, A01NYUB (SEN0313): https://wiki.dfrobot.com/sen0313/
- [H3] Core Electronics, A01NYUB: https://core-electronics.com.au/a01nyub-waterproof-ultrasonic-sensor.html
- [H4] ProtoSupplies, JSN-SR04T V3.0: https://protosupplies.com/product/jsn-sr04t-v3-0-waterproof-ultrasonic-range-finder/
- [H5] LaskaKit, JSN-SR04T 3.0 sheet: https://www.laskakit.cz/user/related_files/jsn-sr04t-3_0-2.pdf
- [H6] Espressif, ESP32 datasheet: https://documentation.espressif.com/esp32_datasheet_en.html
- [H7] DFRobot, A02YYUW, UART output and RX pin: https://wiki.dfrobot.com/sen0311/docs/21651

Prices, read on 25 Dec 2026:

- [P1] Kaspi.kz: [ESP32-WROOM-32 Dev Board](https://kaspi.kz/shop/p/esp32-wroom-32-dev-board-ch340c-type-c--153803475/), [JSN-SR04T (1019)](https://kaspi.kz/shop/p/datchik-rasstojanija-arduparts-kz-jsn-sr04t-1019--130690336/)
- [P2] RadioMart.kz, Karaganda: [JSN-SR04T](https://radiomart.kz/datchiki/1963-jsn-sr04t-ultrozvukovoj-datchik-rasstoyaniya-s-vodozasshitoj-9031803400.html)
- [P3] DFRobot: [A02YYUW](https://www.dfrobot.com/product-1935.html), [shipping policy](https://www.dfrobot.com/shipping)
- [P4] Ampermarket.kz, takes no orders until 7 Jan 2027: [breadboard](https://ampermarket.kz/breadboards/breadboard-830-pin/), [wire set](https://ampermarket.kz/wires/65-wires-set/), [female-male wires](https://ampermarket.kz/wires/mama-papa-20cm/), [resistors](https://ampermarket.kz/details/resistors/perm/resistors-025w-1/), [power supply](https://ampermarket.kz/supplies/power/dc-5v-2a/), [DS18B20](https://ampermarket.kz/sensors/climate/ds18b20/)
