#pragma once

#include <cstddef>
#include <cstdint>

// Fixed-size FIFO without heap use. When it is full the oldest item is dropped and counted (D-11).
template <typename T, size_t N>
class RingBuffer {
 public:
  void push(const T& item) {
    if (size_ == N) {
      head_ = (head_ + 1) % N;
      --size_;
      ++dropped_;
    }
    items_[(head_ + size_) % N] = item;
    ++size_;
  }

  bool peek(T& out) const {
    if (size_ == 0) return false;
    out = items_[head_];
    return true;
  }

  void pop() {
    if (size_ == 0) return;
    head_ = (head_ + 1) % N;
    --size_;
  }

  size_t size() const { return size_; }
  uint32_t dropped() const { return dropped_; }
  static constexpr size_t capacity() { return N; }

 private:
  T items_[N];
  size_t head_ = 0;
  size_t size_ = 0;
  uint32_t dropped_ = 0;
};
