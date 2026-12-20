// Part of main.cpp's single translation unit: included once from there, in order, after
// the includes and globals it uses. Moved out of main.cpp unchanged.
// Lines read over USB: NODE-ID, a receiver's run receipt, the rule bench's START/STOP/STATUS
// and the scenario bench's NODES,START/STOP/STATUS.
#pragma once

// The scenario bench (bench/scenario), with the Nodes page open: NODES,START and NODES,STOP
// act as a tap on 6/9 RUN and answer NODES,START,1,<run> or NODES,START,0,<reason> (the same
// for STOP). NODES,STATUS answers
// NODES,STATE,<page open>,<phase 0 idle 1 starting 2 running 3 stopping>,<nodes heard: 1 ch6, 2 ch9>,
// <ready>,<run>,<result as the page shows it>.
static void nodesCommand(const char* line) {
    const auto now = millis();
    const auto& g = nodeController.group;
    if (!strcmp(line, "NODES,STATUS")) {
        const unsigned heard = (g.peers[0].fresh(now) ? 1 : 0) | (g.peers[1].fresh(now) ? 2 : 0);
        Serial.printf("NODES,STATE,%d,%d,%u,%d,%u,%s\n", nodeController.enabled(), int(g.phase), heard,
                      g.ready(now), unsigned(g.lastRun), g.outcome);
    } else if (!strcmp(line, "NODES,START") || !strcmp(line, "NODES,STOP")) {
        const char* refused = app.benchNodes(!strcmp(line, "NODES,START"), now);
        if (refused) Serial.printf("%s,0,%s\n", line, refused);
        else Serial.printf("%s,1,%u\n", line, unsigned(g.lastRun));
    }
}

// The unattended bench (bench/rules): START,<profile id>,<TIMED|SINGLE|12 MIN|SLOW>[,<channel>]
// answers START,<id>,1 (START,<id>,1,<channel> when a channel was named) or
// START,<id>,0,<reason>; when the Wi-Fi radio failed to start, START,<id>,0,radio,<call>,0x<esp_err_t>
// (the radio is off and the next START may be tried). No channel means channel 1; a channel is for a Wi-Fi profile, and one
// of fixtureChannelAllowed's. STOP answers STOP,<radio still on>,<radio error>; STATUS answers
// STATE,<running>,<radio on>,<radio error>,<radio ready>.
static void benchCommand(const char* line) {
    static constexpr const char* timings[]{"TIMED", "SINGLE", "12 MIN", "SLOW"};
    const auto now = millis();
    if (!strcmp(line, "STATUS")) {
        Serial.printf("STATE,%d,%d,%d,%d\n", schedule.running, active, fault, radioReady);
    } else if (!strcmp(line, "STOP")) {
        const bool on = app.benchStop(now);
        Serial.printf("STOP,%d,%d\n", on, fault);
    } else if (!strncmp(line, "START,", 6)) {
        BenchStart start;
        if (parseBenchStart(line, timings, timingCount, start)) {
            Serial.println("START,0,0,format");
            return;
        }
        const char* refused = start.mode < timingCount
            ? app.benchStart(static_cast<unsigned>(start.id), static_cast<Timing>(start.mode), now, start.channel) : "timing";
        if (refused && !strcmp(refused, App::startFailed)) {
            const char* call = wifiFixture.failedCall();
            Serial.printf("START,%lu,0,radio,%s,0x%x\n", start.id, call ? call : "unknown", unsigned(wifiFixture.failedErr()));
        } else if (refused) Serial.printf("START,%lu,0,%s\n", start.id, refused);
        else if (start.namedChannel) Serial.printf("START,%lu,1,%u\n", start.id, start.channel);
        else Serial.printf("START,%lu,1\n", start.id);
    }
}

static void readReceiverResult() {
    static char line[48];
    static unsigned used = 0;
    static bool invalid = false;
    for (unsigned budget = 0; budget < sizeof line && Serial.available(); ++budget) {
        int c = Serial.read();
        if (c == '\n') {
            line[used] = 0;
            if(!invalid && !strcmp(line,"NODE-ID")) Serial.println("NODE-ID,HANDHELD");
            if (!invalid) benchCommand(line);
            if (!invalid) nodesCommand(line);
            ReceiverResult receipt{};
            if (!invalid && ReceiverResult::parse(line, receipt) && app.applyReceiverResult(receipt))
                Serial.printf("RUN,receipt=%lu\n", static_cast<unsigned long>(receipt.run));
            used = 0;
            invalid = false;
        } else if (c < 32 || c > 126 || used == sizeof line - 1) {
            invalid = true;
        } else if (!invalid) line[used++] = static_cast<char>(c);
    }
}
