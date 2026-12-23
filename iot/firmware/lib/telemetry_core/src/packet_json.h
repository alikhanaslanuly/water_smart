#pragma once

#include <cstddef>

#include "device_clock.h"
#include "types.h"

constexpr size_t kPacketJsonSize = 384;

// Body of POST /api/v1/measurements. device_id and session_id must match [A-Za-z0-9_-]{1,64}.
// The level fields are omitted when sensor_ok is false (D-03). Returns false if it does not fit.
bool write_packet_json(const Reading& r, const char* device_id, const char* session_id,
                       const DeviceClock& clock, char (&out)[kPacketJsonSize]);
