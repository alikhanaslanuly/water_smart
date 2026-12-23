#include "device_clock.h"

#include <cstdio>
#include <cstring>

namespace {

// Days since 1970-01-01 in the Gregorian calendar. Not timegm(): it does not exist on the ESP32.
int64_t days_from_civil(int64_t y, int m, int d) {
  y -= m <= 2;
  const int64_t era = y / 400;
  const int64_t yoe = y - era * 400;
  const int64_t doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
  const int64_t doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097 + doe - 719468;
}

void civil_from_days(int64_t z, int& y, int& m, int& d) {
  z += 719468;
  const int64_t era = z / 146097;
  const int64_t doe = z - era * 146097;
  const int64_t yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
  const int64_t doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
  const int64_t mp = (5 * doy + 2) / 153;
  d = static_cast<int>(doy - (153 * mp + 2) / 5 + 1);
  m = static_cast<int>(mp < 10 ? mp + 3 : mp - 9);
  y = static_cast<int>(yoe + era * 400 + (m <= 2));
}

}  // namespace

void format_iso_utc(int64_t utc_ms, char (&out)[kIsoTimeSize]) {
  if (utc_ms < 0) utc_ms = 0;
  constexpr int64_t kDayMs = 86400000;
  int y, mo, d;
  civil_from_days(utc_ms / kDayMs, y, mo, d);
  const int ms = static_cast<int>(utc_ms % kDayMs);
  char text[80];  // large enough for any int, so the compiler can prove that nothing is cut
  std::snprintf(text, sizeof text, "%04d-%02d-%02dT%02d:%02d:%02d.%03dZ", y, mo, d, ms / 3600000,
                ms / 60000 % 60, ms / 1000 % 60, ms % 1000);
  std::memcpy(out, text, kIsoTimeSize - 1);
  out[kIsoTimeSize - 1] = '\0';
}

bool parse_server_time(const char* health_json, int64_t& utc_ms) {
  const char* p = std::strstr(health_json, "\"server_time\"");
  if (!p) return false;
  p += std::strlen("\"server_time\"");
  while (*p == ' ' || *p == ':') ++p;
  if (*p++ != '"') return false;

  int y, mo, d, h, mi, s, used = 0;
  if (std::sscanf(p, "%4d-%2d-%2dT%2d:%2d:%2d%n", &y, &mo, &d, &h, &mi, &s, &used) != 6) return false;
  p += used;
  int ms = 0;
  if (*p == '.') {
    int scale = 100;
    for (++p; *p >= '0' && *p <= '9'; ++p, scale /= 10) ms += (*p - '0') * scale;
  }
  if (*p != 'Z' || y < 2026 || mo < 1 || mo > 12 || d < 1 || d > 31) return false;
  utc_ms = (((days_from_civil(y, mo, d) * 24 + h) * 60 + mi) * 60 + s) * 1000 + ms;
  return true;
}
