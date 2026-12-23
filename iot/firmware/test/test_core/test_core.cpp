// Tests of the hardware-independent part. Run on the computer: pio test -e native

#include <unity.h>

#include <cmath>
#include <cstring>
#include <set>
#include <string>
#include <vector>

#include "level_filter.h"
#include "uart_frame.h"
#include "uploader.h"

namespace {

constexpr Geometry kGeo{35.0f, 3.0f, 25.0f, 1.0f};
constexpr int64_t kUtc = 1798106400000;  // 2026-12-24T10:00:00Z

int64_t now_ms = 0;
int64_t fake_uptime() { return now_ms; }
uint32_t zero_random() { return 0; }

struct NoLock : Lock {
  void acquire() override {}
  void release() override {}
};

// API with a unique key on seq, like the real one. Failures are switched on by the tests.
struct FakeApi : Transport {
  bool wifi = true;
  bool health_ok = true;
  int fail_status = 0;         // answer this instead of accepting
  bool lose_answers = false;   // the packet is stored but the device sees a timeout
  int request_ms = 0;          // how long a request takes
  std::vector<uint32_t> order;
  std::set<uint32_t> stored;
  std::vector<int64_t> times;
  std::string last_body;
  int health_calls = 0;
  ReadingBuffer* overflow = nullptr;  // filled during the request to imitate a long outage

  bool connected() override { return wifi; }
  int post_measurement(const char* json) override {
    times.push_back(now_ms);
    now_ms += request_ms;
    last_body = json;
    if (overflow) {
      for (uint32_t i = 0; i < kBufferCapacity; ++i) {
        Reading r;
        r.seq = 1000 + i;
        overflow->push(r);
      }
      overflow = nullptr;
    }
    if (fail_status) return fail_status;
    const uint32_t seq = std::strtoul(std::strstr(json, "\"seq\":") + 6, nullptr, 10);
    const bool fresh = stored.insert(seq).second;
    if (lose_answers) return -11;
    order.push_back(seq);
    return fresh ? 201 : 200;
  }
  bool fetch_server_time(int64_t& utc_ms) override {
    ++health_calls;
    if (!health_ok) return false;
    utc_ms = kUtc + now_ms;
    return true;
  }
};

struct Device {
  ReadingBuffer& buffer;
  NoLock lock;
  FakeApi api;
  DeviceClock clock;
  Uploader uploader{buffer, lock, api, clock, "esp32-001", "b7c1f3a2", fake_uptime, zero_random};
  uint32_t seq = 0;

  explicit Device(ReadingBuffer& b) : buffer(b) {}
  void measure() {
    Reading r;
    r.seq = ++seq;
    r.uptime_ms = now_ms;
    r.level_cm = 12.4f;
    r.raw_level_cm = 12.7f;
    r.sensor_ok = true;
    buffer.push(r);
  }
  // Runs the device for a while: one reading every 5 s, the sender in between.
  void run(int64_t duration_ms) {
    const int64_t end = now_ms + duration_ms;
    int64_t next_reading = now_ms;
    while (now_ms < end) {
      if (now_ms >= next_reading) {
        measure();
        next_reading += 5000;
      }
      now_ms += uploader.step() + 1;
    }
  }
};

// 720 readings are too big for the stack of some systems, every test gets a clean one.
ReadingBuffer* shared = nullptr;

}  // namespace

void setUp() {
  now_ms = 0;
  delete shared;
  shared = new ReadingBuffer;
}
void tearDown() {}

// ---- filter ----

void test_median_removes_a_spike() {
  const float d[] = {22.6f, 22.7f, 16.0f, 22.5f, 22.6f};
  const Reading r = make_reading(d, 5, kGeo);
  TEST_ASSERT_TRUE(r.sensor_ok);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 12.4f, r.level_cm);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 12.4f, r.raw_level_cm);
}

void test_pings_out_of_range_are_not_used() {
  const float d[] = {NAN, 2.0f, 22.0f, 23.0f, 24.0f};  // no echo, blind zone, three good ones
  const Reading r = make_reading(d, 5, kGeo);
  TEST_ASSERT_TRUE(r.sensor_ok);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 12.0f, r.level_cm);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 13.0f, r.raw_level_cm);
}

void test_too_few_good_pings_is_a_sensor_fault() {
  const float d[] = {NAN, NAN, 450.0f, 22.0f, 22.0f};
  TEST_ASSERT_FALSE(make_reading(d, 5, kGeo).sensor_ok);
}

void test_empty_vessel_is_zero_not_negative() {
  const float d[] = {35.2f, 35.3f, 35.2f, 35.1f, 35.2f};
  const Reading r = make_reading(d, 5, kGeo);
  TEST_ASSERT_TRUE(r.sensor_ok);
  TEST_ASSERT_EQUAL_FLOAT(0.0f, r.level_cm);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, -0.2f, r.raw_level_cm);
}

void test_median_of_an_even_number() {
  const float v[] = {4, 1, 3, 2};
  TEST_ASSERT_EQUAL_FLOAT(2.5f, median(v, 4));
}

// ---- UART frame ----

void test_uart_frame_from_the_datasheet() {
  UartFrameParser p;
  uint16_t mm = 0;
  TEST_ASSERT_FALSE(p.feed(0xFF, mm));
  TEST_ASSERT_FALSE(p.feed(0x07, mm));
  TEST_ASSERT_FALSE(p.feed(0xA1, mm));
  TEST_ASSERT_TRUE(p.feed(0xA7, mm));
  TEST_ASSERT_EQUAL_UINT16(1953, mm);
}

void test_uart_parser_recovers_after_garbage() {
  UartFrameParser p;
  uint16_t mm = 0;
  int frames = 0;
  // Tail of a frame, a frame with a wrong checksum, then a good one.
  for (uint8_t b : {0xA1, 0xA7, 0xFF, 0x01, 0x02, 0x99, 0xFF, 0x07, 0xA1, 0xA7}) frames += p.feed(b, mm);
  TEST_ASSERT_EQUAL_INT(1, frames);
  TEST_ASSERT_EQUAL_UINT16(1953, mm);
}

void test_uart_parser_accepts_ff_as_low_byte() {
  UartFrameParser p;
  uint16_t mm = 0;
  int frames = 0;
  for (uint8_t b : {0xFF, 0x00, 0xFF, 0xFE}) frames += p.feed(b, mm);
  TEST_ASSERT_EQUAL_INT(1, frames);
  TEST_ASSERT_EQUAL_UINT16(255, mm);
}

// ---- time and JSON ----

void test_time_format_and_parsing() {
  char text[kIsoTimeSize];
  format_iso_utc(kUtc + 7, text);
  TEST_ASSERT_EQUAL_STRING("2026-12-24T10:00:00.007Z", text);
  format_iso_utc(1835395199999, text);  // leap year
  TEST_ASSERT_EQUAL_STRING("2028-02-28T23:59:59.999Z", text);

  int64_t ms = 0;
  TEST_ASSERT_TRUE(parse_server_time("{\"status\":\"ok\",\"server_time\":\"2026-12-24T10:00:01.250Z\"}", ms));
  TEST_ASSERT_TRUE(ms == kUtc + 1250);
  TEST_ASSERT_TRUE(parse_server_time("{\"server_time\": \"2026-12-24T10:00:01Z\"}", ms));
  TEST_ASSERT_TRUE(ms == kUtc + 1000);
  TEST_ASSERT_FALSE(parse_server_time("{\"status\":\"ok\"}", ms));
  TEST_ASSERT_FALSE(parse_server_time("{\"server_time\":\"2026-12-24T10:00:01+05:00\"}", ms));
  TEST_ASSERT_FALSE(parse_server_time("{\"server_time\":\"2026-12", ms));
}

void test_json_of_a_valid_reading() {
  Reading r;
  r.seq = 123;
  r.uptime_ms = 5000;
  r.level_cm = 12.4f;
  r.raw_level_cm = 12.7f;
  r.sensor_ok = true;
  DeviceClock clock;
  clock.sync(kUtc, 5000);
  char json[kPacketJsonSize];
  TEST_ASSERT_TRUE(write_packet_json(r, "esp32-001", "b7c1f3a2", clock, json));
  TEST_ASSERT_EQUAL_STRING(
      "{\"device_id\":\"esp32-001\",\"session_id\":\"b7c1f3a2\",\"seq\":123,\"water_level_cm\":12.40,"
      "\"raw_level_cm\":12.70,\"sensor_ok\":true,\"measured_at\":\"2026-12-24T10:00:00.000Z\"}",
      json);
}

void test_json_of_a_sensor_fault_has_no_level() {
  Reading r;
  r.seq = 1;
  DeviceClock clock;
  clock.sync(kUtc, 0);
  char json[kPacketJsonSize];
  TEST_ASSERT_TRUE(write_packet_json(r, "esp32-001", "b7c1f3a2", clock, json));
  TEST_ASSERT_NULL(std::strstr(json, "level_cm"));
  TEST_ASSERT_NOT_NULL(std::strstr(json, "\"sensor_ok\":false"));
}

void test_json_fits_with_the_longest_identifiers() {
  Reading r;
  r.seq = UINT32_MAX;
  r.level_cm = r.raw_level_cm = -100.25f;
  r.sensor_ok = true;
  DeviceClock clock;
  clock.sync(kUtc, 0);
  const std::string id(64, 'a');
  char json[kPacketJsonSize];
  TEST_ASSERT_TRUE(write_packet_json(r, id.c_str(), id.c_str(), clock, json));
}

// ---- buffer and delivery ----

void test_full_buffer_drops_the_oldest() {
  RingBuffer<int, 3> b;
  for (int i = 1; i <= 5; ++i) b.push(i);
  int oldest = 0;
  TEST_ASSERT_TRUE(b.peek(oldest));
  TEST_ASSERT_EQUAL_INT(3, oldest);
  TEST_ASSERT_EQUAL_UINT32(2, b.dropped());
  TEST_ASSERT_EQUAL_UINT32(3, b.size());
}

void test_backoff_is_within_1_and_30_seconds() {
  for (uint32_t failures = 0; failures < 40; ++failures) {
    for (uint32_t rnd : {0u, 1u, 12345u, UINT32_MAX}) {
      const uint32_t pause = backoff_ms(failures, rnd);
      TEST_ASSERT_TRUE(pause >= 1000 && pause <= 30000);
    }
  }
  TEST_ASSERT_EQUAL_UINT32(1000, backoff_ms(0, 0));
  TEST_ASSERT_EQUAL_UINT32(4000, backoff_ms(2, 2000));
}

void test_wifi_outage_of_two_minutes_loses_nothing() {
  Device d(*shared);
  d.run(60000);
  d.api.wifi = false;
  d.run(120000);
  TEST_ASSERT_EQUAL_UINT32(24, d.buffer.size());
  d.api.wifi = true;
  d.run(60000);
  TEST_ASSERT_EQUAL_UINT32(0, d.buffer.size());
  TEST_ASSERT_EQUAL_UINT32(d.seq, d.api.order.size());
  for (uint32_t i = 0; i < d.seq; ++i) TEST_ASSERT_EQUAL_UINT32(i + 1, d.api.order[i]);
}

void test_lost_answer_is_repeated_and_counted_as_duplicate() {
  Device d(*shared);
  d.api.lose_answers = true;
  d.measure();
  d.uploader.step();
  TEST_ASSERT_EQUAL_UINT32(1, d.buffer.size());
  d.api.lose_answers = false;
  now_ms += 1000;
  d.uploader.step();
  TEST_ASSERT_EQUAL_UINT32(0, d.buffer.size());
  TEST_ASSERT_EQUAL_UINT32(1, d.uploader.stats().duplicates);
}

void test_pause_is_counted_from_the_end_of_a_timeout() {
  Device d(*shared);
  d.api.fail_status = -11;
  d.api.request_ms = 3000;
  d.measure();
  while (d.api.times.size() < 6) now_ms += d.uploader.step() + 1;
  for (size_t i = 1; i < d.api.times.size(); ++i) {
    const int64_t pause = d.api.times[i] - d.api.times[i - 1] - 3000;
    TEST_ASSERT_TRUE(pause >= 1000 && pause <= 30200);
  }
}

void test_retry_codes_keep_the_reading() {
  for (int status : {-1, 404, 429, 500, 503}) {
    setUp();
    Device d(*shared);
    d.api.fail_status = status;
    d.measure();
    d.uploader.step();
    TEST_ASSERT_EQUAL_UINT32(1, d.buffer.size());
    TEST_ASSERT_FALSE(d.uploader.stopped());
  }
}

void test_400_skips_the_reading_and_takes_the_time_again() {
  Device d(*shared);
  d.api.fail_status = 400;
  d.measure();
  d.measure();
  d.uploader.step();
  TEST_ASSERT_EQUAL_UINT32(1, d.buffer.size());
  TEST_ASSERT_EQUAL_UINT32(1, d.uploader.stats().rejected);
  d.api.fail_status = 0;
  d.uploader.step();
  TEST_ASSERT_EQUAL_INT(2, d.api.health_calls);
  TEST_ASSERT_EQUAL_UINT32(2, d.api.order[0]);
}

void test_401_stops_sending_and_keeps_the_buffer() {
  Device d(*shared);
  d.api.fail_status = 401;
  d.measure();
  d.uploader.step();
  TEST_ASSERT_TRUE(d.uploader.stopped());
  d.api.fail_status = 0;
  d.run(60000);
  TEST_ASSERT_EQUAL_UINT32(1, d.api.times.size());
  TEST_ASSERT_EQUAL_UINT32(d.seq, d.buffer.size());
}

void test_reading_before_time_sync_gets_the_time_of_measurement() {
  Device d(*shared);
  d.api.health_ok = false;
  d.measure();  // at uptime 0
  d.uploader.step();
  TEST_ASSERT_EQUAL_UINT32(0, d.api.times.size());
  TEST_ASSERT_EQUAL_UINT32(1, d.buffer.size());
  now_ms = 60000;
  d.api.health_ok = true;
  d.uploader.step();
  TEST_ASSERT_NOT_NULL(std::strstr(d.api.last_body.c_str(), "2026-12-24T10:00:00.000Z"));
}

void test_overflow_during_a_request_removes_nothing_extra() {
  Device d(*shared);
  d.measure();
  d.api.overflow = &d.buffer;
  d.uploader.step();
  TEST_ASSERT_EQUAL_UINT32(kBufferCapacity, d.buffer.size());
  Reading oldest;
  d.buffer.peek(oldest);
  TEST_ASSERT_EQUAL_UINT32(1000, oldest.seq);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_median_removes_a_spike);
  RUN_TEST(test_pings_out_of_range_are_not_used);
  RUN_TEST(test_too_few_good_pings_is_a_sensor_fault);
  RUN_TEST(test_empty_vessel_is_zero_not_negative);
  RUN_TEST(test_median_of_an_even_number);
  RUN_TEST(test_uart_frame_from_the_datasheet);
  RUN_TEST(test_uart_parser_recovers_after_garbage);
  RUN_TEST(test_uart_parser_accepts_ff_as_low_byte);
  RUN_TEST(test_time_format_and_parsing);
  RUN_TEST(test_json_of_a_valid_reading);
  RUN_TEST(test_json_of_a_sensor_fault_has_no_level);
  RUN_TEST(test_json_fits_with_the_longest_identifiers);
  RUN_TEST(test_full_buffer_drops_the_oldest);
  RUN_TEST(test_backoff_is_within_1_and_30_seconds);
  RUN_TEST(test_wifi_outage_of_two_minutes_loses_nothing);
  RUN_TEST(test_lost_answer_is_repeated_and_counted_as_duplicate);
  RUN_TEST(test_pause_is_counted_from_the_end_of_a_timeout);
  RUN_TEST(test_retry_codes_keep_the_reading);
  RUN_TEST(test_400_skips_the_reading_and_takes_the_time_again);
  RUN_TEST(test_401_stops_sending_and_keeps_the_buffer);
  RUN_TEST(test_reading_before_time_sync_gets_the_time_of_measurement);
  RUN_TEST(test_overflow_during_a_request_removes_nothing_extra);
  return UNITY_END();
}
