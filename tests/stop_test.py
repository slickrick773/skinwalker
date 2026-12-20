import app_host

# STOP can be touched whatever was started and wherever from. A run started over USB (the bench's START) from a
# page that does not hold its pad had no STOP on the screen at all: 311 of the 318 profiles, started from the
# landing page. Now the frame carries a STOP button for as long as anything runs.
suffix = r"""
int main() {
    for (Size size : {Size{480,320}, Size{320,480}}) {
        now = 0;
        radioReady = true;
        schedule = {};
        active = fault = false;
        selected = 0;
        timing = Timing::Timed;
        emulatorInput.reset();
        App app{uint8_t(size.width > size.height)};
        app.refresh(0);
        unsigned started = 0;
        for (std::size_t i = 0; i < profileCount; ++i) {
            if (app.benchStart(profiles[i].id, Timing::Single, now)) continue;
            ++started;
            app.refresh(now);
            assert(schedule.running);
            // The frame's button, in the band above the places: the one thing there to touch, and it stops the run.
            const auto hits = app.hits(size);
            skateboard::Action stop = 0;
            for (int y = size.height - 50; y >= size.height - 110 && !stop; y -= 4)
                for (int x = size.width - 1; x >= size.width / 2 && !stop; x -= 4) stop = hits.at({x, y});
            assert(stop);
            app.perform(stop);
            app.refresh(now);
            assert(!schedule.running && !active);
        }
        assert(started == profileCount);
    }
}
"""

app_host.run(suffix)
print("STOP: every profile started the bench's way from the landing page has a STOP to touch, both ways up, and it stops the run.")
