#ifdef SENSOR_UART

#include <cmath>

#include "config.h"
#include "level_sensor.h"
#include "uart_frame.h"

namespace {

// A02YYUW, A01NYUB, JSN-SR04T V3.0 in mode 1. The module sends a frame by itself every 100-300 ms.
class UartSensor : public LevelSensor {
 public:
  void begin() override { Serial2.begin(9600, SERIAL_8N1, kPinSensorRx, -1); }

  float read_distance_cm() override {
    // Frames that waited in the driver are old, a new one is needed.
    while (Serial2.available()) Serial2.read();
    parser_.reset();
    const uint32_t start = millis();
    while (millis() - start < kFrameTimeoutMs) {
      while (Serial2.available()) {
        uint16_t mm;
        if (parser_.feed(static_cast<uint8_t>(Serial2.read()), mm)) return mm > 0 ? mm / 10.0f : NAN;
      }
      delay(2);
    }
    return NAN;
  }

  const char* name() const override { return "UART ultrasonic sensor"; }

 private:
  static constexpr uint32_t kFrameTimeoutMs = 350;
  UartFrameParser parser_;
};

}  // namespace

std::unique_ptr<LevelSensor> make_sensor() { return std::unique_ptr<LevelSensor>(new UartSensor); }

#endif
