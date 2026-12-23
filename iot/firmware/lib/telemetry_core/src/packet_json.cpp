#include "packet_json.h"

#include <cstdio>

bool write_packet_json(const Reading& r, const char* device_id, const char* session_id,
                       const DeviceClock& clock, char (&out)[kPacketJsonSize]) {
  char measured_at[kIsoTimeSize];
  format_iso_utc(clock.to_utc_ms(r.uptime_ms), measured_at);
  char levels[80] = "";
  if (r.sensor_ok) {
    std::snprintf(levels, sizeof levels, "\"water_level_cm\":%.2f,\"raw_level_cm\":%.2f,",
                  static_cast<double>(r.level_cm), static_cast<double>(r.raw_level_cm));
  }
  const int n = std::snprintf(out, sizeof out,
                              "{\"device_id\":\"%s\",\"session_id\":\"%s\",\"seq\":%lu,%s"
                              "\"sensor_ok\":%s,\"measured_at\":\"%s\"}",
                              device_id, session_id, static_cast<unsigned long>(r.seq), levels,
                              r.sensor_ok ? "true" : "false", measured_at);
  return n > 0 && static_cast<size_t>(n) < sizeof out;
}
