// Part of main.cpp's single translation unit: included once from there, in order, after
// the includes and globals it uses. Moved out of main.cpp unchanged.
// The pads' run: loading a fixture into the BLE or Wi-Fi radio and following the schedule.
#pragma once

// Use the same bounded host as the node link. Only non-connectable fixtures,
// no scan response, with the controller deadline in milliseconds.
struct FixtureRadio {
    bool isAdvertising() const { return ble_gap_adv_active(); }
    bool stop() {
        // The controller deadline can fall between isAdvertising() and this call.
        const int result = ble_gap_adv_stop();
        return result == 0 || result == BLE_HS_EALREADY;
    }
    bool start(unsigned seconds) {
        if (!seconds || seconds > INT32_MAX / 1000) return false;
        ble_gap_adv_params params{};
        params.conn_mode = BLE_GAP_CONN_MODE_NON;
        params.disc_mode = BLE_GAP_DISC_MODE_NON;
        params.itvl_min = params.itvl_max = 160;
        return ble_gap_adv_start(BLE_OWN_ADDR_RANDOM, nullptr, seconds * 1000, &params, nullptr, nullptr) == 0;
    }
};
static FixtureRadio fixtureRadio;

static bool loadProfile(const Profile& profile) {
    auto payload = advertisement(profile);
    if (!payload.size) return false;
    auto address = fixtureAddress(profile);
    return !ble_hs_id_set_rnd(address.data()) && !ble_gap_adv_set_data(reinterpret_cast<const uint8_t*>(payload.bytes), payload.size);
}

static std::size_t loadedProfile;

static void radioTick(uint32_t now) {
    if (nodeController.enabled() || nodeController.fault()) return; // The Nodes page owns BLE until the group is idle.
    if (schedule.expire(now)) Serial.println("EMU,expired=1");
    auto phase = schedule.phase(now);
    const auto nextProfile = schedule.individual ? selected
        : schedule.timing == Timing::Slow ? familyVariant(selected, schedule.slowVariant(now))
        : transmissionProfile(selected, now - schedule.began);
    if (profiles[selected].wifiAddress) {
        const bool wasActive = active;
        active = wifiFixture.on();
        if (wifiFixture.error() || (wasActive && !active && schedule.on(now) && phase == transmitPhase)) {
            fault = true;
            schedule.stop();
        }
        if (active && (!schedule.on(now) || phase != transmitPhase || loadedProfile != nextProfile || fault)) {
            if (!wifiFixture.stop()) { fault = true; schedule.stop(); }
            active = wifiFixture.on();
        }
        if (!active && schedule.on(now) && !fault) {
            if (wifiFixture.start(profiles[nextProfile], schedule.remaining(now), fixtureChannel)) {
                loadedProfile = nextProfile;
                transmitPhase = phase;
                schedule.recordTransmission(phase);
                schedule.recordVariant(schedule.individual ? 0 : variantPosition(selected, nextProfile));
            } else {
                fault = true;
                schedule.stop();
                // The fixture said which call failed; with its radio confirmed off, the USB
                // bench may clear this fault and try again (App::benchStart).
                startRefused = !wifiFixture.on() && !wifiFixture.error();
                Serial.printf("EMU,start_failed=%s,err=0x%x,radio_off=%d\n", wifiFixture.failedCall() ? wifiFixture.failedCall() : "?",
                              unsigned(wifiFixture.failedErr()), int(startRefused));
            }
            active = wifiFixture.on();
        }
    } else if (radioReady) {
        auto* adv = &fixtureRadio;
        const bool observed = adv->isAdvertising();
        // A finite controller timeout can end the previous transmission
        // before this loop gets to its quiet interval or deadline.
        if ((!active && observed) ||
            (active && !observed && phase == transmitPhase) ||
            (observed && schedule.on(now) && phase != transmitPhase)) {
            fault = true;
            schedule.stop();
            Serial.println("EMU,unexpected_state=1");
        }
        active = observed;
        if (active && schedule.on(now) && !fault && loadedProfile != nextProfile) {
            const bool stopped = adv->stop();
            active = adv->isAdvertising();
            if (!stopped || active) {
                fault = true;
                schedule.stop();
            }
        }
        const bool want = schedule.on(now) && !fault;
        if (want != active) {
            const bool ok = want
                ? loadProfile(profiles[nextProfile]) && adv->start(schedule.remaining(now))
                : adv->stop();
            active = adv->isAdvertising();
            if (!ok || active != want) {
                fault = true;
                schedule.stop();
                if (active) adv->stop();
                active = adv->isAdvertising();
            } else if (want) {
                schedule.recordTransmission(phase);
                schedule.recordVariant(schedule.individual ? 0 : variantPosition(selected, nextProfile));
                loadedProfile = nextProfile;
                transmitPhase = phase;
            }
            Serial.printf("EMU,radio_on=%d,ok=%d,elapsed_ms=%lu\n", active,
                          ok && active == want, static_cast<unsigned long>(now - schedule.began));
        }
    }
    phase = schedule.phase(now);
    if (phase != reported || active != reportedActive || fault != reportedFault) {
        reported = phase;
        reportedActive = active;
        reportedFault = fault;
        Serial.printf("EMU,phase=%u,radio_on=%d,error=%d\n", phase, active, fault);
    }
}
