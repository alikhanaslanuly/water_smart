#pragma once

#include <cstdint>

#include "device_clock.h"
#include "packet_json.h"
#include "ring_buffer.h"
#include "types.h"

constexpr size_t kBufferCapacity = 720;  // one hour at 5 s (D-11)
constexpr uint32_t kBackoffMinMs = 1000;
constexpr uint32_t kBackoffMaxMs = 30000;

using ReadingBuffer = RingBuffer<Reading, kBufferCapacity>;

// Network side of the device. Both calls may block for the request timeout (3 s).
class Transport {
 public:
  virtual ~Transport() = default;
  virtual bool connected() = 0;
  // HTTP status, or a value <= 0 on timeout and connection errors.
  virtual int post_measurement(const char* json) = 0;
  // UTC from GET /health.
  virtual bool fetch_server_time(int64_t& utc_ms) = 0;
};

// Protects the buffer shared by the measuring and the sending task. Never held during a request.
class Lock {
 public:
  virtual ~Lock() = default;
  virtual void acquire() = 0;
  virtual void release() = 0;
};

struct UploadStats {
  uint32_t stored = 0;      // 201
  uint32_t duplicates = 0;  // 200: an earlier attempt had arrived, only its answer was lost
  uint32_t rejected = 0;    // 400: the packet is skipped
  uint32_t failures = 0;    // attempts that will be repeated
  int last_status = 0;
};

// Pause after the given number of failures in a row: 1, 2, 4 ... 30 s with jitter,
// always within 1 to 30 s (D-10).
uint32_t backoff_ms(uint32_t failures, uint32_t random);

// Sends the buffer oldest first. A reading leaves the buffer only after a final answer.
class Uploader {
 public:
  Uploader(ReadingBuffer& buffer, Lock& lock, Transport& transport, DeviceClock& clock,
           const char* device_id, const char* session_id, int64_t (*uptime_ms)(),
           uint32_t (*random)())
      : buffer_(buffer), lock_(lock), transport_(transport), clock_(clock),
        device_id_(device_id), session_id_(session_id), uptime_ms_(uptime_ms), random_(random) {}

  // Makes at most one delivery attempt. Returns the pause in ms before the next call.
  uint32_t step();

  // The key was rejected (401): nothing is sent any more, the buffer is kept.
  bool stopped() const { return stopped_; }
  const UploadStats& stats() const { return stats_; }

 private:
  static constexpr uint32_t kIdleMs = 100;

  uint32_t retry_later();
  void remove(uint32_t seq);

  ReadingBuffer& buffer_;
  Lock& lock_;
  Transport& transport_;
  DeviceClock& clock_;
  const char* device_id_;
  const char* session_id_;
  int64_t (*uptime_ms_)();
  uint32_t (*random_)();
  UploadStats stats_;
  int64_t next_attempt_ms_ = 0;
  uint32_t failures_in_row_ = 0;
  bool stopped_ = false;
};
