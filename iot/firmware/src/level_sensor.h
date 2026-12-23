#pragma once

#include <memory>

// Distance sensor. One call is one ping, so the filter and the stand logger see raw values.
class LevelSensor {
 public:
  virtual ~LevelSensor() = default;
  virtual void begin() = 0;
  // Distance to the surface in cm, or NAN if there was no valid answer. Blocks for up to 350 ms.
  virtual float read_distance_cm() = 0;
  virtual const char* name() const = 0;
};

// The implementation is selected by the build flag SENSOR_FAKE, SENSOR_UART or SENSOR_TRIG_ECHO.
std::unique_ptr<LevelSensor> make_sensor();
