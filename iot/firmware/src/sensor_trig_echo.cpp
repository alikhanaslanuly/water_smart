#ifdef SENSOR_TRIG_ECHO

#include <cmath>

#include "config.h"
#include "level_sensor.h"

namespace {

// JSN-SR04T V3.0 in the default mode 0.
class TrigEchoSensor : public LevelSensor {
 public:
  void begin() override {
    pinMode(kPinSensorTx, OUTPUT);
    digitalWrite(kPinSensorTx, LOW);
    pinMode(kPinSensorRx, INPUT);
  }

  float read_distance_cm() override {
    delay(kPauseMs);  // the echo of the previous ping must fade
    digitalWrite(kPinSensorTx, HIGH);
    delayMicroseconds(20);
    digitalWrite(kPinSensorTx, LOW);
    const unsigned long echo_us = pulseIn(kPinSensorRx, HIGH, kEchoTimeoutUs);
    if (echo_us == 0) return NAN;
    const float cm_per_us = (331.3f + 0.606f * kAirTempC) / 10000.0f;
    return static_cast<float>(echo_us) * cm_per_us / 2;
  }

  const char* name() const override { return "JSN-SR04T, trigger/echo"; }

 private:
  static constexpr uint32_t kPauseMs = 60;
  static constexpr unsigned long kEchoTimeoutUs = 40000;
};

}  // namespace

std::unique_ptr<LevelSensor> make_sensor() { return std::unique_ptr<LevelSensor>(new TrigEchoSensor); }

#endif
