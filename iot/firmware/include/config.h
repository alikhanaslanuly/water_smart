#pragma once

#include <Arduino.h>

#include "level_filter.h"

// Wi-Fi name, API address and key. Copy secrets.example.h to secrets.h; git ignores secrets.h.
#if __has_include("secrets.h")
#include "secrets.h"
#else
#warning "include/secrets.h not found, using placeholders from secrets.example.h"
#include "secrets.example.h"
#endif

constexpr uint32_t kIntervalMs = 5000;        // agreed by the whole team (D-01), do not change alone
constexpr uint32_t kHttpTimeoutMs = 3000;     // D-10
constexpr uint32_t kWifiRetryMs = 15000;

// Same pins for every sensor. They are free on ESP32 DevKit boards and are not strapping pins.
constexpr int kPinSensorRx = 26;  // from the sensor: TX of the UART models or ECHO after the divider
constexpr int kPinSensorTx = 25;  // to the sensor: TRIG; not used by the UART models

// Geometry of the stand, see docs/12-hardware.md. ref_height_cm is found by calibration:
// distance to the bottom of the empty vessel. For A01NYUB use {60, 28, 25, 1}.
#if defined(SENSOR_TRIG_ECHO)
constexpr Geometry kGeometry{55.0f, 23.0f, 25.0f, 1.0f};
#else
constexpr Geometry kGeometry{35.0f, 3.0f, 25.0f, 1.0f};
#endif

// Used only by the trigger/echo driver, UART models calculate the distance themselves.
constexpr float kAirTempC = 22.0f;
