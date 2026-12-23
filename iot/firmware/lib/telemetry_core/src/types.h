#pragma once

#include <cstdint>

// One reading waiting for delivery. Only uptime is stored: UTC is added before sending (D-06).
struct Reading {
  uint32_t seq = 0;
  int64_t uptime_ms = 0;
  float level_cm = 0;      // filtered, valid only if sensor_ok
  float raw_level_cm = 0;  // one unfiltered ping, valid only if sensor_ok
  bool sensor_ok = false;
};
