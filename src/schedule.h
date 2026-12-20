#pragma once

#include <cstdint>

// Slow is for a Wi-Fi family: one variant per transmit window, each followed by a quiet one,
// once through the family. Any other pad started under Slow runs as Single.
enum class Timing : unsigned { Timed, Single, Presence, Slow };
inline constexpr unsigned timingCount = 4;

struct Scenario {
    const char* label;
    unsigned periods;
    uint32_t phaseMs;

    uint32_t totalMs() const { return periods * phaseMs; }
};

inline const Scenario& scenario(Timing timing) {
    static constexpr Scenario scenarios[] = {
        {"6 x 15s ON/OFF", 12, 15000},
        {"1 x 15s ON/OFF", 2, 15000},
        {"12 MIN ON", 1, 720000},
        {"15s PER VARIANT", 2, 15000},
    };
    return scenarios[static_cast<unsigned>(timing)];
}

struct Schedule {
    static constexpr unsigned idlePhase = 255;
    bool running = false;
    bool individual = false;
    uint32_t began = 0;
    unsigned startedWindows = 0;
    unsigned lastStartedPhase = idlePhase;
    Timing timing = Timing::Timed;
    unsigned windows = 1;          // Slow only: how many variants, one transmit window each.
    uint32_t startedVariants = 0;  // One bit per family position whose radio start succeeded.

    void start(uint32_t now, Timing mode = Timing::Timed, unsigned variants = 1) {
        began = now;
        startedWindows = 0;
        startedVariants = 0;
        lastStartedPhase = idlePhase;
        timing = mode;
        windows = mode == Timing::Slow && variants >= 1 && variants <= 32 ? variants : 1;
        running = true;
    }
    Scenario plan() const {
        Scenario plan = scenario(timing);
        if (timing == Timing::Slow) plan.periods = 2 * windows;
        return plan;
    }
    // Slow: which variant this moment belongs to. A variant keeps its place through its quiet window.
    unsigned slowVariant(uint32_t now) const {
        const auto slot = (now - began) / (2 * scenario(timing).phaseMs);
        return slot < windows ? slot : windows - 1;
    }
    void recordVariant(unsigned position) { if (position < 32) startedVariants |= uint32_t{1} << position; }
    unsigned variantsStarted() const {
        unsigned count = 0;
        for (uint32_t bits = startedVariants; bits; bits &= bits - 1) ++count;
        return count;
    }
    void recordTransmission(unsigned phase) {
        if (phase != lastStartedPhase) {
            ++startedWindows;
            lastStartedPhase = phase;
        }
    }
    void stop() { running = false; }
    unsigned phase(uint32_t now) const {
        const auto plan = this->plan();
        const auto elapsed = now - began;
        return running && elapsed < plan.totalMs() ? elapsed / plan.phaseMs : idlePhase;
    }
    bool on(uint32_t now) const {
        const auto current = phase(now);
        return current != idlePhase && current % 2 == 0;
    }
    bool expire(uint32_t now) {
        if (!running || phase(now) != idlePhase) return false;
        stop();
        return true;
    }
    unsigned remaining(uint32_t now) const {
        const auto phaseMs = scenario(timing).phaseMs;
        return phase(now) == idlePhase ? 0 : (phaseMs - (now - began) % phaseMs + 999) / 1000;
    }
    unsigned runRemaining(uint32_t now) const {
        return phase(now) == idlePhase ? 0 : (plan().totalMs() - (now - began) + 999) / 1000;
    }
};
