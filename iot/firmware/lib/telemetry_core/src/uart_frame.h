#pragma once

#include <cstdint>

// Parser of the 4-byte frame FF, high, low, checksum used by A02YYUW, A01NYUB and by
// JSN-SR04T V3.0 in its automatic serial mode. The distance is in millimetres.
class UartFrameParser {
 public:
  // Feed one byte. Returns true when a complete frame with a correct checksum has arrived.
  bool feed(uint8_t byte, uint16_t& distance_mm);
  void reset() { count_ = 0; }

 private:
  uint8_t frame_[4] = {};
  uint8_t count_ = 0;
};
