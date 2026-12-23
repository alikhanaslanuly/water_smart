#include "uploader.h"

#include <algorithm>

uint32_t backoff_ms(uint32_t failures, uint32_t random) {
  const uint32_t ceiling = std::min(kBackoffMaxMs, kBackoffMinMs << std::min<uint32_t>(failures, 5));
  const uint32_t half = ceiling / 2;
  return std::max(kBackoffMinMs, half + random % (half + 1));
}

uint32_t Uploader::step() {
  if (stopped_) return kIdleMs;
  if (!transport_.connected()) {
    // The pause belongs to the lost connection: after a reconnect sending starts at once.
    failures_in_row_ = 0;
    next_attempt_ms_ = 0;
    return kIdleMs;
  }
  const int64_t wait_ms = next_attempt_ms_ - uptime_ms_();
  if (wait_ms > 0) return static_cast<uint32_t>(std::min<int64_t>(kIdleMs, wait_ms));

  Reading reading;
  lock_.acquire();
  const bool has_reading = buffer_.peek(reading);
  lock_.release();
  if (!has_reading) return kIdleMs;

  if (!clock_.synced()) {
    int64_t utc_ms;
    const int64_t asked_ms = uptime_ms_();
    if (!transport_.fetch_server_time(utc_ms)) return retry_later();
    clock_.sync(utc_ms, (asked_ms + uptime_ms_()) / 2);
  }

  char json[kPacketJsonSize];
  const int status = write_packet_json(reading, device_id_, session_id_, clock_, json)
                         ? transport_.post_measurement(json)
                         : 400;
  stats_.last_status = status;

  if (status == 401) {
    stopped_ = true;
    return kIdleMs;
  }
  // Network error, 429 and 5xx (D-10). Any other unexpected code, for example 404 from a wrong
  // address, is also repeated: dropping data because of a configuration mistake would be worse.
  if (status != 201 && status != 200 && status != 400) return retry_later();

  if (status == 201) {
    ++stats_.stored;
  } else if (status == 200) {
    ++stats_.duplicates;
  } else {
    ++stats_.rejected;
    // The usual reason for 400 is a wrong clock, so take the time again before the next packet.
    clock_.invalidate();
  }
  failures_in_row_ = 0;
  remove(reading.seq);
  return 0;
}

uint32_t Uploader::retry_later() {
  ++stats_.failures;
  const uint32_t pause = backoff_ms(failures_in_row_++, random_());
  next_attempt_ms_ = uptime_ms_() + pause;  // counted from the end of the failed request
  return kIdleMs;
}

void Uploader::remove(uint32_t seq) {
  lock_.acquire();
  Reading oldest;
  // During the request a full buffer may already have dropped this reading.
  if (buffer_.peek(oldest) && oldest.seq == seq) buffer_.pop();
  lock_.release();
}
