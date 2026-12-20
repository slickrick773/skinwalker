#include "../src/schedule.h"
#include <cassert>
#include <initializer_list>

int main() {
    for (uint32_t start : {uint32_t{50}, UINT32_MAX - 100}) {
        unsigned expectedPeriods[] = {12, 2, 1, 2};   // Slow with one variant is a single window.
        uint32_t expectedPhaseMs[] = {15000, 15000, 720000, 15000};
        for (unsigned i = 0; i < timingCount; ++i) {
            Schedule schedule;
            assert(!schedule.on(start));
            schedule.start(start, static_cast<Timing>(i));
            const auto periodMs = expectedPhaseMs[i];
            const auto totalMs = periodMs * expectedPeriods[i];
            for (unsigned phase = 0; phase < expectedPeriods[i]; ++phase) {
                const auto now = start + phase * periodMs;
                assert(schedule.phase(now) == phase);
                assert(schedule.on(now) == (phase % 2 == 0));
                assert(schedule.runRemaining(now) == (totalMs - phase * periodMs) / 1000);
                assert(schedule.remaining(now) == periodMs / 1000);
                assert(schedule.remaining(now + periodMs - 1) == 1);
                assert(!schedule.expire(now));
            }
            assert(schedule.expire(start + totalMs));
            assert(!schedule.on(start + totalMs) && schedule.runRemaining(start + totalMs) == 0);
            assert(!schedule.expire(start + totalMs));
            schedule.start(start, static_cast<Timing>(i));
            schedule.stop();
            assert(!schedule.on(start + 1));
        }
        // Slow: nine variants, each 15 s on then 15 s quiet, 4 min 30 s in all, then idle.
        Schedule slow;
        slow.start(start, Timing::Slow, 9);
        assert(slow.plan().periods == 18 && slow.plan().totalMs() == 270000 && slow.runRemaining(start) == 270);
        for (unsigned variant = 0; variant < 9; ++variant) {
            const uint32_t at = start + variant * 30000;
            assert(slow.on(at) && slow.on(at + 14999) && !slow.on(at + 15000) && !slow.on(at + 29999));
            assert(slow.slowVariant(at) == variant && slow.slowVariant(at + 29999) == variant);
            assert(slow.phase(at) == 2 * variant && slow.remaining(at) == 15 && !slow.expire(at + 29999));
            slow.recordVariant(variant);
            slow.recordVariant(variant);
            assert(slow.variantsStarted() == variant + 1);
        }
        assert(slow.expire(start + 270000) && !slow.on(start + 270000));
        slow.start(start, Timing::Slow, 9);
        assert(slow.variantsStarted() == 0);
        slow.start(start, Timing::Timed, 9);     // Only Slow stretches the run.
        assert(slow.plan().periods == 12);
    }
}
