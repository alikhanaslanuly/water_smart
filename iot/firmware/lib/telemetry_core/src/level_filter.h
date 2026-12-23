#pragma once

#include <cstddef>

#include "types.h"

constexpr size_t kPingsPerReading = 5;
constexpr size_t kMinValidPings = 3;

struct Geometry {
  float ref_height_cm;    // sensor face to the bottom, found by calibration
  float min_distance_cm;  // blind zone of the sensor
  float max_level_cm;     // depth of the vessel
  float tolerance_cm;     // allowed excess below 0 and above max_level_cm caused by noise
};

// Middle value of the first n items (mean of the two middle ones if n is even). n must be > 0.
float median(const float* values, size_t n);

// Turns pings into one reading: range check, then the median (FR-12).
// A missing echo is passed as NAN. Fewer than kMinValidPings good pings give sensor_ok = false.
// seq and uptime_ms are left for the caller.
Reading make_reading(const float* distances_cm, size_t n, const Geometry& g);
