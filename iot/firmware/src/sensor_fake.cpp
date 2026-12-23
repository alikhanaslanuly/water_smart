#ifdef SENSOR_FAKE

#include <cmath>

#include "config.h"
#include "level_sensor.h"

namespace {

// SIMULATION. The level rises from 8 to 22 cm in 4 minutes, falls back in 4 minutes, and so on.
// Hold the BOOT button to imitate a disconnected sensor (step 7 of the demo).
class FakeSensor : public LevelSensor {
 public:
  void begin() override { pinMode(kPinBoot, INPUT_PULLUP); }

  float read_distance_cm() override {
    delay(20);
    if (digitalRead(kPinBoot) == LOW) return NAN;
    constexpr uint32_t kHalfMs = 240000;
    const uint32_t t = millis() % (2 * kHalfMs);
    const float share = static_cast<float>(t < kHalfMs ? t : 2 * kHalfMs - t) / kHalfMs;
    const float noise = static_cast<float>(random(-20, 21)) / 100.0f;
    return kGeometry.ref_height_cm - (8.0f + 14.0f * share) + noise;
  }

  const char* name() const override { return "FAKE sensor, SIMULATION"; }

 private:
  static constexpr int kPinBoot = 0;
};

}  // namespace

std::unique_ptr<LevelSensor> make_sensor() { return std::unique_ptr<LevelSensor>(new FakeSensor); }

#endif
