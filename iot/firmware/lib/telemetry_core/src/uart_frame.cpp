#include "uart_frame.h"

#include <cstring>

bool UartFrameParser::feed(uint8_t byte, uint16_t& distance_mm) {
  frame_[count_++] = byte;
  // Drop bytes until the frame starts with the header. A wrong checksum may mean that the
  // header was in the middle of another frame, so the search continues inside the frame.
  while (count_ > 0) {
    if (frame_[0] == 0xFF) {
      if (count_ < 4) return false;
      if (static_cast<uint8_t>(frame_[0] + frame_[1] + frame_[2]) == frame_[3]) {
        distance_mm = static_cast<uint16_t>(frame_[1] << 8 | frame_[2]);
        count_ = 0;
        return true;
      }
    }
    --count_;
    std::memmove(frame_, frame_ + 1, count_);
  }
  return false;
}
