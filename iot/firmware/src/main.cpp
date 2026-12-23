// Smart Drainage telemetry firmware: measure -> filter -> buffer -> POST /api/v1/measurements.
//
// Two tasks share only the buffer. The measuring task keeps the 5 s cadence while the sending
// task waits for Wi-Fi, for an answer or for the next retry.

#include <Arduino.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <esp_random.h>
#include <esp_sntp.h>
#include <esp_timer.h>
#include <sys/time.h>

#include "config.h"
#include "level_sensor.h"
#include "uploader.h"

namespace {

int64_t uptime_ms() { return esp_timer_get_time() / 1000; }

class MutexLock : public Lock {
 public:
  void begin() { mutex_ = xSemaphoreCreateMutex(); }
  void acquire() override { xSemaphoreTake(mutex_, portMAX_DELAY); }
  void release() override { xSemaphoreGive(mutex_); }

 private:
  SemaphoreHandle_t mutex_ = nullptr;
};

class WifiTransport : public Transport {
 public:
  bool connected() override { return WiFi.status() == WL_CONNECTED; }

  int post_measurement(const char* json) override {
    HTTPClient http;
    if (!open(http, API_BASE_URL "/api/v1/measurements")) return -1;
    http.addHeader("Content-Type", "application/json");
    http.addHeader("X-API-Key", DEVICE_API_KEY);
    const int status = http.POST(reinterpret_cast<uint8_t*>(const_cast<char*>(json)), strlen(json));
    if (status == 400) Serial.printf("400: %s\n", http.getString().c_str());
    http.end();
    return status;
  }

  bool fetch_server_time(int64_t& utc_ms) override {
    HTTPClient http;
    if (!open(http, API_BASE_URL "/health")) return false;
    const int status = http.GET();
    // 503 means that the database is down, server_time is still correct.
    const bool ok = (status == 200 || status == 503) && parse_server_time(http.getString().c_str(), utc_ms);
    http.end();
    return ok;
  }

 private:
  static bool open(HTTPClient& http, const char* url) {
    http.setConnectTimeout(kHttpTimeoutMs);
    http.setTimeout(kHttpTimeoutMs);
    http.setReuse(false);
    return http.begin(url);
  }
};

ReadingBuffer buffer;
MutexLock buffer_lock;
WifiTransport transport;
DeviceClock device_clock;
char session_id[9];
std::unique_ptr<LevelSensor> sensor;

void measure_task(void*) {
  uint32_t seq = 0;
  TickType_t wake = xTaskGetTickCount();
  for (;;) {
    const int64_t measured_at = uptime_ms();
    float pings[kPingsPerReading];
    for (float& ping : pings) ping = sensor->read_distance_cm();
    Reading r = make_reading(pings, kPingsPerReading, kGeometry);
    r.seq = ++seq;
    r.uptime_ms = measured_at;

    buffer_lock.acquire();
    buffer.push(r);
    const unsigned waiting = buffer.size();
    const unsigned long dropped = buffer.dropped();
    buffer_lock.release();

    if (r.sensor_ok) {
      Serial.printf("seq %lu: level %.2f cm, raw %.2f cm", static_cast<unsigned long>(r.seq), r.level_cm, r.raw_level_cm);
    } else {
      Serial.printf("seq %lu: SENSOR FAULT", static_cast<unsigned long>(r.seq));
    }
    Serial.printf(", buffer %u, dropped %lu\n", waiting, dropped);
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(kIntervalMs));
  }
}

void sync_clock_from_ntp(const Uploader& uploader) {
  // If the API has rejected a packet, its clock may differ from NTP. Then the server time is
  // used, because the API compares measured_at with its own clock.
  if (uploader.stats().rejected > 0) return;
  if (sntp_get_sync_status() != SNTP_SYNC_STATUS_COMPLETED) return;  // true once per sync
  timeval now;
  gettimeofday(&now, nullptr);
  device_clock.sync(static_cast<int64_t>(now.tv_sec) * 1000 + now.tv_usec / 1000, uptime_ms());
  Serial.println("clock: NTP");
}

void upload_task(void*) {
  Uploader uploader(buffer, buffer_lock, transport, device_clock, DEVICE_ID, session_id, uptime_ms, esp_random);
  int64_t next_wifi_retry = uptime_ms() + kWifiRetryMs;
  bool was_connected = false;
  UploadStats seen;
  for (;;) {
    const bool connected = transport.connected();
    if (connected != was_connected) {
      Serial.printf("wifi: %s %s\n", connected ? "connected" : "lost", connected ? WiFi.localIP().toString().c_str() : "");
      was_connected = connected;
    }
    if (connected) {
      next_wifi_retry = uptime_ms() + kWifiRetryMs;
      sync_clock_from_ntp(uploader);
    } else if (uptime_ms() >= next_wifi_retry) {
      // The core reconnects by itself, but it can give up, for example after the router restarts.
      WiFi.disconnect();
      WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
      next_wifi_retry = uptime_ms() + kWifiRetryMs;
    }

    const bool was_stopped = uploader.stopped();
    const uint32_t pause = uploader.step();
    const UploadStats& now = uploader.stats();
    if (now.failures != seen.failures || now.rejected != seen.rejected) {
      Serial.printf("upload: answer %d, stored %lu, duplicates %lu, rejected %lu, failed attempts %lu\n", now.last_status,
                    static_cast<unsigned long>(now.stored), static_cast<unsigned long>(now.duplicates),
                    static_cast<unsigned long>(now.rejected), static_cast<unsigned long>(now.failures));
      seen = now;
    }
    if (uploader.stopped() && !was_stopped) Serial.println("upload: key rejected (401), sending stopped, buffer kept");
    vTaskDelay(pdMS_TO_TICKS(pause) + 1);
  }
}

}  // namespace

void setup() {
  Serial.begin(115200);
  sensor = make_sensor();
  sensor->begin();
  buffer_lock.begin();

  WiFi.mode(WIFI_STA);
  WiFi.persistent(false);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  configTime(0, 0, "pool.ntp.org", "time.google.com");

  // The random generator is truly random only after the radio has started.
  snprintf(session_id, sizeof session_id, "%08lx", static_cast<unsigned long>(esp_random()));
  Serial.printf("\nSmart Drainage: device %s, session %s, sensor: %s\n", DEVICE_ID, session_id, sensor->name());

  xTaskCreatePinnedToCore(measure_task, "measure", 4096, nullptr, 3, nullptr, 1);
  xTaskCreatePinnedToCore(upload_task, "upload", 8192, nullptr, 1, nullptr, 1);
}

void loop() { vTaskDelete(nullptr); }
