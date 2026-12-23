#include "level_filter.h"

#include <algorithm>
#include <cmath>

namespace {
constexpr size_t kMaxPings = 16;
}

float median(const float* values, size_t n) {
  float sorted[kMaxPings];
  n = std::min(n, kMaxPings);
  std::copy(values, values + n, sorted);
  std::sort(sorted, sorted + n);
  return n % 2 ? sorted[n / 2] : (sorted[n / 2 - 1] + sorted[n / 2]) / 2;
}

Reading make_reading(const float* distances_cm, size_t n, const Geometry& g) {
  float levels[kMaxPings];
  size_t good = 0;
  for (size_t i = 0; i < n && good < kMaxPings; ++i) {
    const float distance = distances_cm[i];
    if (std::isnan(distance) || distance < g.min_distance_cm) continue;
    const float level = g.ref_height_cm - distance;
    if (level < -g.tolerance_cm || level > g.max_level_cm + g.tolerance_cm) continue;
    levels[good++] = level;
  }
  Reading r;
  if (good < kMinValidPings) return r;
  r.sensor_ok = true;
  r.raw_level_cm = levels[0];
  // Noise around an empty vessel must not become a negative level: the API would call it invalid.
  r.level_cm = std::max(0.0f, median(levels, good));
  return r;
}
