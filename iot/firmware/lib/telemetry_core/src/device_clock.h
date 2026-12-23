#pragma once

#include <cstddef>
#include <cstdint>

// UTC as an offset to uptime (D-06). Readings taken before the first synchronisation get
// their time later, from the uptime that was stored with them.
class DeviceClock {
 public:
  void sync(int64_t utc_ms, int64_t uptime_ms) {
    offset_ms_ = utc_ms - uptime_ms;
    synced_ = true;
  }
  void invalidate() { synced_ = false; }
  bool synced() const { return synced_; }
  int64_t to_utc_ms(int64_t uptime_ms) const { return uptime_ms + offset_ms_; }

 private:
  int64_t offset_ms_ = 0;
  bool synced_ = false;
};

constexpr size_t kIsoTimeSize = 25;  // 2026-12-24T10:00:00.000Z and the final zero

void format_iso_utc(int64_t utc_ms, char (&out)[kIsoTimeSize]);

// Reads server_time from the body of GET /health. Accepts YYYY-MM-DDThh:mm:ss[.fraction]Z only.
bool parse_server_time(const char* health_json, int64_t& utc_ms);
