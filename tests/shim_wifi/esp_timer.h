// Desk stand-in: the fixture's expiry timer.
#pragma once
#include <cstdint>
typedef struct shim_timer* esp_timer_handle_t;
typedef struct { void (*callback)(void*); void* arg; const char* name; } esp_timer_create_args_t;
inline int64_t esp_timer_get_time() { return 0; }
// The last timer made with each name is kept, so a test can make it fire.
namespace shim { inline esp_timer_create_args_t made[4]{}; inline int timers = 0;
  inline void fire(const char* name) { for (int i = timers; i-- > 0;) if (!__builtin_strcmp(made[i % 4].name, name)) { made[i % 4].callback(made[i % 4].arg); return; } } }
inline int esp_timer_create(const esp_timer_create_args_t* a, esp_timer_handle_t* t) { shim::made[shim::timers++ % 4] = *a; *t = reinterpret_cast<esp_timer_handle_t>(1); return 0; }
inline int esp_timer_start_once(esp_timer_handle_t, uint64_t) { return 0; }
inline int esp_timer_stop(esp_timer_handle_t) { return 0; }
inline int esp_timer_start_periodic(esp_timer_handle_t, uint64_t) { return 0; }
