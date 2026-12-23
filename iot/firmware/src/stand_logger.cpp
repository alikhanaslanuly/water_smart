// Raw pings to the serial port for the stand (DIP-32) and calibration (DIP-24). No Wi-Fi.
// One line per ping: P,<uptime ms>,<distance cm or empty>. tools/stand_logger.py saves the CSV.

#include <Arduino.h>

#include <cmath>

#include "config.h"
#include "level_sensor.h"

namespace {
std::unique_ptr<LevelSensor> sensor;
constexpr uint32_t kPingPeriodMs = 400;  // longer than the slowest answer of any supported sensor
}  // namespace

void setup() {
  Serial.begin(115200);
  sensor = make_sensor();
  sensor->begin();
  Serial.printf("\n# stand logger, sensor: %s\n", sensor->name());
}

void loop() {
  static TickType_t wake = xTaskGetTickCount();
  const uint32_t t = millis();
  const float distance = sensor->read_distance_cm();
  if (std::isnan(distance)) {
    Serial.printf("P,%lu,\n", static_cast<unsigned long>(t));
  } else {
    Serial.printf("P,%lu,%.2f\n", static_cast<unsigned long>(t), distance);
  }
  vTaskDelayUntil(&wake, pdMS_TO_TICKS(kPingPeriodMs));
}
