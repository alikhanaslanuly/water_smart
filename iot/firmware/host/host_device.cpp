// The device logic of the firmware on a computer: the same filter, buffer, clock and uploader as
// on the ESP32, but with a simulated sensor and an ordinary socket instead of Wi-Fi. It checks
// the delivery against the real API without a board. It does NOT replace the test on the ESP32.
//
// Commands on stdin: "wifi off", "wifi on", "sensor off", "sensor on", "stop" (deliver and quit).

#include <arpa/inet.h>
#include <netdb.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>

#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <mutex>
#include <random>
#include <string>
#include <thread>

#include "level_filter.h"
#include "uploader.h"

namespace {

using Clock = std::chrono::steady_clock;
const Clock::time_point start = Clock::now();
std::mt19937 rng{std::random_device{}()};
std::atomic<bool> wifi{true}, sensor{true}, quit{false};

int64_t uptime_ms() {
  return std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now() - start).count();
}
uint32_t random_u32() {
  static std::mt19937 gen{std::random_device{}()};
  return gen();
}
void sleep_ms(int64_t ms) { std::this_thread::sleep_for(std::chrono::milliseconds(ms)); }

class StdLock : public Lock {
 public:
  void acquire() override { m_.lock(); }
  void release() override { m_.unlock(); }

 private:
  std::mutex m_;
};

class SocketTransport : public Transport {
 public:
  SocketTransport(std::string host, std::string port, std::string key)
      : host_(std::move(host)), port_(std::move(port)), key_(std::move(key)) {}

  bool connected() override { return wifi; }
  int post_measurement(const char* json) override {
    std::string answer;
    return request("POST /api/v1/measurements", json, answer);
  }
  bool fetch_server_time(int64_t& utc_ms) override {
    std::string answer;
    const int status = request("GET /health", "", answer);
    return (status == 200 || status == 503) && parse_server_time(answer.c_str(), utc_ms);
  }

 private:
  int request(const std::string& line, const std::string& body, std::string& answer) {
    addrinfo hints{}, *address = nullptr;
    hints.ai_family = AF_INET;
    hints.ai_socktype = SOCK_STREAM;
    if (getaddrinfo(host_.c_str(), port_.c_str(), &hints, &address) != 0) return -1;
    const int fd = socket(AF_INET, SOCK_STREAM, 0);
    const timeval timeout{3, 0};
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof timeout);
    setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &timeout, sizeof timeout);
    int status = -1;
    if (connect(fd, address->ai_addr, address->ai_addrlen) == 0) {
      const std::string text = line + " HTTP/1.1\r\nHost: " + host_ + "\r\nConnection: close\r\nX-API-Key: " + key_ +
                               "\r\nContent-Type: application/json\r\nContent-Length: " + std::to_string(body.size()) +
                               "\r\n\r\n" + body;
      if (send(fd, text.data(), text.size(), MSG_NOSIGNAL) == static_cast<ssize_t>(text.size())) {
        char chunk[1024];
        for (ssize_t n; (n = recv(fd, chunk, sizeof chunk, 0)) > 0;) answer.append(chunk, n);
        if (!wifi || std::sscanf(answer.c_str(), "HTTP/1.%*d %d", &status) != 1) status = -1;
      }
    }
    close(fd);
    freeaddrinfo(address);
    return status;
  }

  std::string host_, port_, key_;
};

ReadingBuffer buffer;
StdLock buffer_lock;

void measure_loop(int interval_ms) {
  constexpr Geometry geometry{35.0f, 3.0f, 25.0f, 1.0f};
  std::normal_distribution<float> noise(0.0f, 0.15f);
  for (uint32_t seq = 1; !quit; ++seq) {
    const int64_t due = static_cast<int64_t>(seq - 1) * interval_ms;
    while (!quit && uptime_ms() < due) sleep_ms(5);
    if (quit) return;
    const int64_t measured_at = uptime_ms();
    float pings[kPingsPerReading];
    for (float& p : pings) p = sensor ? 25.0f - 3.0f * std::sin(measured_at / 60000.0f) + noise(rng) : NAN;
    Reading r = make_reading(pings, kPingsPerReading, geometry);
    r.seq = seq;
    r.uptime_ms = measured_at;
    buffer_lock.acquire();
    buffer.push(r);
    buffer_lock.release();
    std::printf("generated %u\n", seq);
    std::fflush(stdout);
  }
}

size_t waiting() {
  buffer_lock.acquire();
  const size_t n = buffer.size();
  buffer_lock.release();
  return n;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc != 6) {
    std::fprintf(stderr, "usage: host_device <host> <port> <api key> <device id> <interval ms>\n");
    return 2;
  }
  char session[9];
  std::snprintf(session, sizeof session, "%08x", random_u32());
  std::printf("session %s\n", session);
  std::fflush(stdout);

  SocketTransport transport(argv[1], argv[2], argv[3]);
  DeviceClock clock;
  Uploader uploader(buffer, buffer_lock, transport, clock, argv[4], session, uptime_ms, random_u32);
  std::atomic<bool> done{false};
  std::thread sending([&] {
    while (!done) sleep_ms(uploader.step() + 1);
  });
  std::thread measuring(measure_loop, std::atoi(argv[5]));

  for (std::string command; std::getline(std::cin, command) && command != "stop";) {
    if (command == "wifi off") wifi = false;
    if (command == "wifi on") wifi = true;
    if (command == "sensor off") sensor = false;
    if (command == "sensor on") sensor = true;
  }
  quit = true;
  measuring.join();
  for (int i = 0; i < 600 && waiting() > 0 && !uploader.stopped(); ++i) sleep_ms(100);
  done = true;
  sending.join();
  const UploadStats& s = uploader.stats();
  std::printf("stored %u duplicates %u rejected %u failures %u left %zu dropped %u\n", s.stored, s.duplicates, s.rejected,
              s.failures, waiting(), buffer.dropped());
  return waiting() == 0 ? 0 : 1;
}
