import app_host

suffix = r'''
int main() {
    for (const auto& entry : skinwalkerThemes) assert(validateTheme(*entry.theme));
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
        // The USB bench command: one signal alone, by profile id, as its opened pad runs it.
        assert(!std::strcmp(app.benchStart(profileCount + 1, Timing::Single, now), "profile"));
        assert(!app.benchStart(47, Timing::Single, now));
        assert(schedule.running && active && selected == 46 && schedule.individual && schedule.timing == Timing::Single);
        assert(fixtureChannel == 1);
        assert(!std::strcmp(app.benchStart(48, Timing::Single, now), "busy"));
        assert(!app.benchStop(now) && !schedule.running && !active);
        assert(!app.benchStart(2, Timing::Slow, now) && schedule.timing == Timing::Single);  // Slow is for a family.
        assert(!app.benchStop(now));
        // A Wi-Fi signal on a chosen channel; BLE only on 1; no channel the fixture may not use.
        assert(profiles[46].wifiAddress && !profiles[1].wifiAddress);
        assert(!std::strcmp(app.benchStart(47, Timing::Single, now, 12), "channel") && !schedule.running);
        assert(!std::strcmp(app.benchStart(47, Timing::Single, now, 52), "channel") && !schedule.running);
        assert(!std::strcmp(app.benchStart(2, Timing::Single, now, 6), "channel") && !schedule.running);
        assert(!std::strcmp(app.benchStart(47, Timing::Single, now, 13), "channel") && !schedule.running);
        assert(!std::strcmp(app.benchStart(47, Timing::Single, now, 144), "channel") && !schedule.running);
        assert(!std::strcmp(app.benchStart(47, Timing::Single, now, 173), "channel") && !schedule.running);
        // A Wi-Fi start that fails with the radio off: refused as "start", the fault cleared,
        // and the next start goes ahead without a restart.
        failNextStart = true;
        assert(!std::strcmp(app.benchStart(47, Timing::Presence, now, 36), App::startFailed));
        assert(!fault && !startRefused && !schedule.running && !active);
        assert(!app.benchStart(47, Timing::Presence, now, 6) && active);
        assert(!app.benchStop(now));
        // Another fault (a stop the driver refused, a BLE failure) still needs a restart.
        fault = true;
        assert(!std::strcmp(app.benchStart(47, Timing::Single, now), "radio"));
        // A failed pad start leaves its fault for the bench to clear.
        startRefused = true;
        assert(!app.benchStart(47, Timing::Single, now) && !fault);
        assert(!app.benchStop(now));
        for (unsigned channel : {6u, 11u, 36u, 48u, 149u, 165u}) {
            assert(!app.benchStart(47, Timing::Presence, now, channel) && fixtureChannel == channel);
            assert(!app.benchStop(now));
        }
        {
            static constexpr const char* names[]{"TIMED", "SINGLE", "12 MIN", "SLOW"};
            BenchStart b;
            assert(!parseBenchStart("START,47,SINGLE", names, 4, b) && b.id == 47 && b.mode == 1 && b.channel == 1 && !b.namedChannel);
            assert(!parseBenchStart("START,47,12 MIN,149", names, 4, b) && b.mode == 2 && b.channel == 149 && b.namedChannel);
            assert(!parseBenchStart("START,5,SINGLE,6", names, 4, b) && b.id == 5 && b.mode == 1 && b.channel == 6);
            assert(!parseBenchStart("START,5,FAST,6", names, 4, b) && b.mode == 4);
            assert(!parseBenchStart("START,5,SINGLEX", names, 4, b) && b.mode == 4);
            assert(parseBenchStart("START,5,SINGLE,", names, 4, b) && parseBenchStart("START,5,SINGLE,6x", names, 4, b));
            assert(parseBenchStart("START,5,SINGLE,-6", names, 4, b) && parseBenchStart("START,x,SINGLE", names, 4, b));
            assert(parseBenchStart("START,70000,SINGLE", names, 4, b) && parseBenchStart("START,5,SINGLE,300", names, 4, b));
            for (unsigned c = 0; c < 200; ++c)
                assert(fixtureChannelAllowed(c) == ((c >= 1 && c <= 11) || c == 36 || c == 40 || c == 44 || c == 48 ||
                                                    c == 149 || c == 153 || c == 157 || c == 161 || c == 165));
        }
        nodeController.enter();
        assert(!std::strcmp(app.benchStart(47, Timing::Single, now), "nodes"));
        nodeController.leave();
        fault = true;
        assert(!std::strcmp(app.benchStart(47, Timing::Single, now), "radio"));
        fault = false;
        app.refresh(now);
        schedule = {};
        selected = 0;

        Sink sink;
        uint16_t strip[480 * 32];
        Runtime runtime(app, size, strip, 480 * 32, 32);
        auto frame = [&] {
            for (int i = 0; i < 100 && runtime.busy(); ++i) runtime.step(now, sink);
            assert(runtime.inputReady());
        };
        auto pointer = [&](PointerPhase phase, Point point) {
            runtime.pointer({phase, point, app.generation()});
        };
        auto tap = [&](Point point) {
            pointer(PointerPhase::Down, point);
            pointer(PointerPhase::Up, point);
            frame();
        };
        auto swipeUp = [&] {
            const Point p{65, size.height / 2};
            pointer(PointerPhase::Down, p);
            pointer(PointerPhase::Move, {p.x, p.y - 48});
            pointer(PointerPhase::Move, {p.x, p.y - 128});
            pointer(PointerPhase::Up, {p.x, 65});
            frame();
        };
        auto swipeDown = [&] {
            const Point p{65, size.height / 2 - 40};
            pointer(PointerPhase::Down, p);
            pointer(PointerPhase::Move, {p.x, p.y + 48});
            pointer(PointerPhase::Move, {p.x, p.y + 128});
            pointer(PointerPhase::Up, {p.x, size.height - 60});
            frame();
        };
        auto pad = [&](unsigned id) {
            const auto hits = app.hits(size);
            Rect seen{};
            for (int y = 44; y < size.height; ++y) {
                for (int x = 0; x < size.width; ++x) {
                    const auto* hit = hits.find({x,y});
                    if (hit && hit->enabled && hit->identity == id) {
                        // A family pad's OPEN strip is a second hit under the run area: one pad.
                        Rect whole = hit->rect;
                        const auto* below = hits.find({whole.x + whole.w / 2, whole.y + whole.h});
                        if (below && below->identity == id && below != hit)
                            whole.h = below->rect.y + below->rect.h - whole.y;
                        return whole;
                    }
                }
            }
            return seen;
        };
        auto center = [](Rect r) {
            assert(r.w >= 44 && r.h >= 44);
            return Point{r.x + r.w / 2, r.y + r.h / 2};
        };
        Strict painter;
        auto paint = [&] {
            painter.words.clear();
            app.paint(painter, size, app.theme());
        };
        auto contains = [&](const char* label) {
            for (const auto& text : painter.words) if (text == label) return true;
            return false;
        };
        // Settings rows wrap a long value at full size: upright, a node row's value takes two lines.
        auto wrapped = [&](const char* whole, std::initializer_list<const char*> lines) {
            if (contains(whole)) return true;
            for (const char* line : lines) if (!contains(line)) return false;
            return true;
        };
        auto listening = [&] { return wrapped("LISTENING 4F2A", {"LISTENING", "4F2A"}); };

        assert(runtime.start());
        frame();
        paint();
        assert(contains("SKINWALKER") && !contains("SYNTHETIC") && !active);
        app.saveFault=true;app.refresh(now);paint();assert(contains("SAVE FAULT"));
        assert(!app.benchStart(2, Timing::Single, now));
        app.refresh(now);paint();assert(!contains("SAVE FAULT") && contains("TRANSMITTING"));
        assert(!app.benchStop(now));app.refresh(now);paint();assert(contains("SAVE FAULT"));
        app.saveFault=false;app.refresh(now);paint();assert(!contains("SAVE FAULT"));
        {   // The node link's radio would not stop sending when NODES was left. The pads page says RADIO FAULT too
            // (leaving NODES used to hide it), and nothing is started over it: not by a pad, not by the USB bench.
            // How much of the page answers a touch: the pads do when a run can start, and not when it cannot.
            auto live = [&] {
                unsigned n = 0;
                for (int y = 60; y < size.height - 60; y += 10) for (int x = 5; x < size.width; x += 10) n += app.hits(size).at({x, y}) != 0;
                return n;
            };
            assert(!contains("RADIO FAULT"));
            const unsigned before = live();
            assert(before);
            nodeController.stuck = true;
            app.refresh(now); paint();
            assert(contains("RADIO FAULT") && live() < before);
            assert(!std::strcmp(app.benchStart(47, Timing::Single, now), "radio") && !schedule.running && !active);
            nodeController.stuck = false;               // The radio confirmed it is off the air.
            app.refresh(now); paint();
            assert(!contains("RADIO FAULT") && live() == before);
        }
        for (unsigned i = 0; i < ProfilePads::categoryCount; ++i) {
            const auto rect = navBarItemBounds(size, ProfilePads::categoryCount, i);
            assert(app.hits(size).at(center(rect)) != 0);
        }
        {
            // Open a family to pick one signal: DASH CAM (first id 145) holds 19.
            ProfilePads open{50, 2};
            open.canStart = true;
            open.category = ProfilePads::Cameras;
            open.populate();
            assert(open.openable(144) && open.openable(144)->count == 19);
            assert(!open.openable(43));  // WATCHGUARD VID: one signal, nothing to open.
            const Size grid{480, 280};
            const auto hits0 = open.hits(grid);
            open.offset = 60;
            open.open(145);
            assert(open.single() && open.count == 19 && !open.offset);
            assert(open.entries[0] == 145 && open.entries[8] == 246);  // 70MAI 1 ... NAME BLACKVUE
            assert(!open.openable(144));
            const auto first = open.layout(grid).pad(0, 0);
            const auto hits1 = open.hits(grid);
            assert(hits1.at({first.x + first.w / 2, first.y + first.h - 4}) == 50 + 144);  // whole pad runs it
            open.close(grid);                                   // The header's back arrow: where it was opened.
            assert(!open.single() && open.offset == 60);
            (void)hits0;
        }
        {
            // In the families grid a family pad's bottom third opens it; the rest runs the family.
            ProfilePads open{50, 2};
            open.canStart = true;
            open.category = ProfilePads::Hacker;  // FLIPPER (id 1) has four signals and is first.
            open.populate();
            const Size grid{480, 280};
            const auto pad0 = open.layout(grid).pad(0, 0);
            const auto hits = open.hits(grid);
            assert(open.entries[0] == 1 && open.openable(0));
            assert(hits.at({pad0.x + pad0.w / 2, pad0.y + 8}) == 50);
            assert(hits.at({pad0.x + pad0.w / 2, pad0.y + pad0.h - 4}) == open.openAction(0));
        }
        {
            // Every pad, in every place, grid and opened family, idle, slow and running, is written at full
            // size and inside its pad: words whole, notes too. Two pads across upright, three on its side.
            struct Full : Painter {
                std::vector<std::pair<Rect, std::string>> texts;
                int across = 0;
                void fill(Rect, uint16_t) override {}
                void text(Rect r, const char* text, uint16_t, int scale = 1) override {
                    if (scale != 2 || int(std::strlen(text)) * 12 > r.w + 2 || r.h < 14) std::printf("not at full size: %s\n", text);
                    assert(scale == 2 && int(std::strlen(text)) * 12 <= r.w + 2 && r.h >= 14);
                    texts.push_back({r, text});
                }
            };
            const Size grid{size.width, size.width > size.height ? 230 : 390};
            const auto words = [](const char* name) {           // Broken between words or after a hyphen, no more.
                std::string all;
                for (; *name; ++name) if (*name != ' ') all += *name;
                return all;
            };
            unsigned looked = 0;
            const auto look = [&](ProfilePads& all) {
                const auto l = all.layout(grid);
                assert(l.columns == (size.width > size.height ? 3 : 2));
                for (unsigned n = 0; n < all.count; ++n) {
                    const unsigned index = all.entries[n] - 1;
                    for (bool running : {false, true}) {
                        if (running && index >= profileCount) continue;
                        all.canStop = running; all.canStart = !running;
                        all.selected = running ? index : 0;
                        all.variant = profileCount;
                        if (running && !all.single() && groupLabel(index)) all.variant = familyFor(index)->ids[0] - 1;
                        ProfilePads one = all;                  // This pad alone, whole.
                        one.entries[0] = all.entries[n]; one.count = 1; one.offset = 0;
                        const auto pad = one.layout(grid).pad(0, 0);
                        Full f;
                        one.paint(f, grid, app.theme());
                        std::string got;
                        for (const auto& t : f.texts) {
                            assert(t.first.y >= pad.y && t.first.y + t.first.h <= pad.y + pad.h);
                            for (char c : t.second) if (c != ' ') got += c;
                        }
                        for (std::size_t a = 1; a < f.texts.size(); ++a) assert(f.texts[a].first.y >= f.texts[a - 1].first.y + f.texts[a - 1].first.h);
                        const char* name = index >= profileCount ? ProfilePads::external[index - profileCount].label
                            : !all.single() && groupLabel(index) ? groupLabel(index) : profiles[index].label;
                        int longest = 0, word = 0;
                        for (const char* c = name; *c; ++c) {
                            word = *c == ' ' ? 0 : word + 1;
                            longest = std::max(longest, word);
                            if (*c == '-' && word > 3) word = 0;
                        }
                        if (longest > ProfilePads::letters || got.find(words(name)) != 0) std::printf("pad name: %s\n", name);
                        assert(longest <= ProfilePads::letters && got.find(words(name)) == 0);
                        ++looked;
                    }
                }
            };
            for (bool slow : {false, true}) for (bool wifi : {false, true}) for (bool individual : {false, true})
                for (unsigned c = 0; c < ProfilePads::categoryCount; ++c) {
                    ProfilePads all{50, 2};
                    all.toys = true; all.slow = slow; all.vendorRadio = wifi; all.individual = individual; all.category = c;
                    all.duration = 720;
                    all.populate();
                    look(all);
                    if (individual) continue;
                    const ProfilePads closed = all;
                    for (unsigned n = 0; n < closed.count; ++n) if (closed.openable(closed.entries[n] - 1)) {
                        ProfilePads inside = closed;
                        inside.open(closed.entries[n]);
                        look(inside);
                    }
                }
            assert(looked > 1000);
        }
        {
            // An opened family is a page: its name and the back arrow in the header, no BACK pad. Back
            // returns to the pads, and the menu is the chip again.
            const Point chip{15, 15};
            const auto strip = [&](unsigned id) {
                const Rect r = pad(id);
                return Point{r.x + r.w / 2, r.y + r.h - 8};
            };
            tap(strip(3)); paint();                             // TILE
            assert(contains("TILE") && contains("TILE FEEC") && !contains("BACK") && !contains("FIND MY") && !contains("OPEN 3"));
            tap(chip); paint();
            assert(contains("FIND MY") && contains("OPEN 3") && !contains("TILE FEEC") && app.route() == 1);
            tap(strip(3));
            tap(center(navBarItemBounds(size, ProfilePads::categoryCount, 1)));
            paint();
            assert(contains("SKINWALKER") && contains("FLIPPER"));  // Another place closes it too.
            tap(center(navBarItemBounds(size, ProfilePads::categoryCount, 0)));
            // A run inside it keeps the page; the arrow rests until the run is over.
            tap(strip(3)); tap(center(pad(4))); now += 100; app.tick(now); paint();
            assert(schedule.running && schedule.individual && selected == 3 && contains("STOP"));
            tap(chip); paint();
            assert(schedule.running && contains("TILE FEEC"));
            tap(center(pad(4))); now += 100; radioTick(now); app.tick(now); paint();
            assert(!schedule.running && !active && contains("TILE FEEC"));
            tap(chip); paint();
            assert(contains("FIND MY") && !contains("TILE FEEC"));
            schedule = {}; selected = 0; app.tick(now);
        }
        ProfilePads catalog{50, 2};
        bool accessible[profileCount]{};
        catalog.toys = true;  // ADULT TOYS on: its pad joins HACKER.
        for (bool wifi : {false, true}) {
            catalog.vendorRadio = wifi;
            for (unsigned category = 0; category < catalog.categoryCount; ++category) {
                catalog.category = category;
                catalog.individual = true;
                catalog.populate();
                for (unsigned n = 0; n < catalog.count; ++n) {
                    const unsigned id = catalog.entries[n];
                    if (id <= profileCount) accessible[id - 1] = true;
                }
                catalog.individual = false;
                catalog.populate();
                for (unsigned n = 0; n < catalog.count; ++n) {
                    const unsigned id = catalog.entries[n];
                    if (id >= 44 && id <= profileCount && !ProfilePads::adultToy(id)) assert(familyFor(id - 1));
                }
            }
        }
        for (unsigned i = 38; i < profileCount; ++i) assert(accessible[i] || i == 125 || i == 275);  // 126: Genetec control, no pad.
        catalog.toys = false; catalog.category = ProfilePads::Hacker; catalog.individual = false; catalog.populate();
        for (unsigned n = 0; n < catalog.count; ++n) assert(!ProfilePads::adultToy(catalog.entries[n]));
        const Point chip{15, 15};
        app.tick(0);
        tap({size.width - 18, 16});
        paint();
        app.tick(1000);
        paint();
        assert(contains("STATUS") && contains("BATTERY") && contains("BLE RADIO"));
        assert(contains("UPTIME") && contains("1:01:01") && contains("82 KB") && contains("NO CELL"));
        tap(chip);
        tap(chip);
        tap({size.width * 5 / 6, 60});
        paint();
        assert(contains("VOLUME") && contains("KEY CLICK") && contains("VERSION"));
        swipeUp(); paint();
        assert(contains("NODES"));
        tap(painter.nodesPoint); paint();
        assert(listening() && contains("SEARCHING") && contains("WAIT") && contains("NO RUN") && !contains("PAIR") && !active);
        // Adding and swapping sit below what a run needs.
        swipeUp(); paint();
        assert(contains("SWAP") && contains("ADD"));
        // ADD opens thirty seconds in which a node with no network is taken; it closes by itself.
        tap(painter.nodeAddPoint); app.tick(now); paint();
        assert(nodeController.group.adding(now) && contains("ADD 0:30"));
        now+=nodekit::addMs; app.tick(now); paint();
        assert(!nodeController.group.adding(now) && contains("ADD"));
        for(unsigned i=0;i<2;++i) {
            auto& peer=nodeController.group.peers[i]; peer.seen=true; peer.at=now;
            peer.report.channel=i?9:6; peer.id[2]=peer.report.idA[2]=uint8_t(i+1);
            peer.report.challengeA=6+i; peer.report.network=0x4F2A;
        }
        now+=1000; app.tick(now); swipeDown(); paint();
        assert(contains("START") && wrapped("000001 IDLE 0:01", {"000001", "IDLE 0:01"}));
        swipeUp(); paint();
        // SWAP hands the channels over; START waits until each node reports from its new one.
        tap(painter.nodeSwapPoint); now+=1000; app.tick(now); paint();
        assert(nodeController.group.peers[0].id[2]==2 && !nodeController.group.ready(now));
        // USB bench: no START until the page would offer it.
        assert(!std::strcmp(app.benchNodes(true, now), "ready") && nodeController.group.phase==nodekit::Group::Idle);
        tap(painter.nodeSwapPoint);
        for(auto& peer:nodeController.group.peers) peer.at=now+1000;
        now+=1000; app.tick(now); swipeDown(); paint();
        assert(nodeController.group.peers[0].id[2]==1 && contains("START"));
        {
            // USB bench: NODES,START and NODES,STOP take the row's own path, and only when a tap would.
            const auto before = nodeController.group;
            assert(!std::strcmp(app.benchNodes(false, now), "idle"));
            nodeController.leave();
            assert(!std::strcmp(app.benchNodes(true, now), "page") && nodeController.group.phase==nodekit::Group::Idle);
            nodeController.enter();
            // A radio that would not stop: START is not offered, and neither a tap's path nor the bench's starts a run.
            nodeController.stuck = true;
            assert(!std::strcmp(app.benchNodes(true, now), "radio") && nodeController.group.phase==nodekit::Group::Idle);
            app.nodeRun(now);assert(nodeController.group.phase==nodekit::Group::Idle);
            now+=1000; app.tick(now); paint();
            assert(!contains("START") && contains("WAIT") && wrapped("RADIO FAULT 4F2A", {"RADIO", "FAULT 4F2A"}));
            nodeController.stuck = false;
            for(auto& peer:nodeController.group.peers) peer.at=now;
            now+=1000; app.tick(now); paint();
            assert(contains("START"));
            assert(!app.benchNodes(true, now) && nodeController.group.phase==nodekit::Group::Starting);
            assert(nodeController.group.lastRun && nodeController.group.command.kind==nodekit::Kind::Start);
            paint();
            assert(contains("STOP") && contains("REMAINING"));
            assert(!std::strcmp(app.benchNodes(true, now), "busy"));
            assert(!app.benchNodes(false, now) && nodeController.group.phase==nodekit::Group::Stopping);
            assert(nodeController.group.command.kind==nodekit::Kind::Stop);
            assert(!std::strcmp(app.benchNodes(false, now), "stopping"));
            nodeController.group = before;
            paint();
        }
        tap(painter.nodeStartPoint); paint();
        assert(nodeController.group.phase==nodekit::Group::Starting && contains("STOP"));
        tap(painter.nodeStartPoint); paint();
        assert(nodeController.group.phase==nodekit::Group::Stopping);
        nodeController.group={}; nodeController.group.network=0x4F2A;
        tap(chip); paint();
        assert(contains("SETTINGS") && contains("VOLUME"));
        {
            // The header's nodes symbol, left of the battery, opens Nodes from home; back returns home.
            tap(chip); paint();
            assert(!contains("VOLUME"));
            const auto hits = app.hits(size);
            const Action battery = hits.at({size.width - 18, 16});
            Point nodesAt{};
            for (int x = size.width - 18; x > size.width / 2 && !nodesAt.x; --x)
                if (const Action a = hits.at({x, 16}); a && a != battery) nodesAt = {x, 16};
            assert(battery && nodesAt.x);
            tap(nodesAt); paint();
            assert(nodeController.enabled() && listening());
            tap(chip); paint();
            assert(!nodeController.enabled() && !contains("VOLUME") && !listening());
            tap(chip); paint();
            assert(contains("SETTINGS"));
        }
        tap({size.width / 6, 60});
        paint();
        assert(contains("SETTINGS") && !contains("SYNTHETIC") && wrapped("SIGNAL TRAIL", {"SIGNAL", "TRAIL"}));
        tap({40, 115}); // Screen: theme
        paint();
        assert(contains("SLIME"));
        tap({40, 115});
        paint();
        assert(contains("BLACKOUT"));
        tap({size.width / 2, 60}); // Emulation tab
        tap({40, 115});
        paint();
        assert(contains("SINGLE"));
        tap({40, 115});
        paint();
        assert(contains("12 MIN"));
        assert(app.theme().accent == palette::blackout.accent && app.takeSettingsChange());
        assert(app.dimAfterMs() == 60000);
        const DisplaySettings saved = app.displaySettings();
        App restored{0};
        restored.loadSettings(saved);
        assert(restored.theme().accent == palette::blackout.accent && restored.displaySettings().valid());
        BacklightPolicy backlight;
        backlight.after(app.dimAfterMs());
        backlight.wake(100);
        assert(backlight.level(60099, 80) == 80);
        assert(backlight.level(60100, 80) == BacklightPolicy::dimPercent);
        assert(backlight.pointer(PointerPhase::Down, 60100));
        assert(backlight.pointer(PointerPhase::Up, 60101));
        assert(backlight.level(60101, 80) == 80);
        backlight.after(0);
        assert(!backlight.dimmed(120000));
        tap(chip);
        assert(!schedule.running && !active);

        assert(!pad(7).h && !pad(1).h);
        const Rect first = pad(2);
        {
            // Two across upright, three on its side, all one size.
            const bool side = size.width > size.height;
            const Rect last = pad(side ? 6 : 3), under = pad(side ? 24 : 6);
            assert(first.h <= ProfilePads::padHeight && first.h >= ProfilePads::lowest && last.h == first.h && last.y == first.y && last.w == first.w);
            assert(under.x == first.x && under.y > first.y);
        }
        tap(center(navBarItemBounds(size, 5, 4)));
        paint();
        assert(contains("SAMSARA") && contains("AIRLINK"));
        // Both newly runnable Fleet cards use the normal touch and STOP path.
        for (unsigned id : {53u, 48u}) {
            assert(pad(id).h >= 44);
            tap(center(pad(id)));
            assert(active && selected == id - 1 && profiles[selected].wifiAddress);
            tap(center(pad(id)));
            assert(!schedule.running && !active);
        }
        fixtureChannel = 36;   // As a USB bench run may leave it: a pad's tap sends on channel 1.
        tap(center(pad(42)));
        assert(schedule.running && active && selected==41 && fixtureChannel == 1);
        tap(center(pad(42)));
        assert(!schedule.running && !active);
        tap(center(navBarItemBounds(size, 5, 2)));
        assert(pad(9).h && !pad(2).h && !pad(14).h);
        for (unsigned step=0; step<40 && pad(40).h<44; ++step) swipeUp();
        assert(pad(40).h>=44 && !pad(41).h);
        tap(center(pad(40)));paint();
        assert(active && selected==39 && contains("STOP") && contains("A"));
        now=schedule.began+7500;radioTick(now);runtime.step(now,sink);frame();paint();
        assert(active && contains("B"));
        tap(center(pad(40)));assert(!schedule.running && !active);
        for (unsigned step=0; step<40 && pad(43).h<44; ++step) swipeUp();
        tap(center(pad(43)));assert(schedule.running && active && selected==42);
        tap(center(pad(43)));assert(!schedule.running && !active);
        tap(center(navBarItemBounds(size, 5, 1)));
        assert(pad(1).h && !pad(9).h && !pad(18).h && !pad(21).h && !pad(22).h);
        tap(center(pad(1)));
        paint();
        assert(contains("FLIPPER") && contains("3082") && contains("STOP"));
        tap(center(pad(1)));
        assert(!active);
        tap(center(navBarItemBounds(size, 5, 3)));
        for (unsigned step = 0; step < profileCount && pad(34).h < first.h; ++step) swipeUp();
        assert(pad(34).h == first.h);
        assert(!schedule.running && !active);
        // Field's vendor fixture uses the same real touch and Last Run actions.
        while (!pad(39).h) swipeUp();
        tap(center(pad(39)));
        assert(active && selected == 38 && schedule.running);
        tap(center(pad(39)));
        assert(!active && !schedule.running);
        tap(chip);tap({size.width/2,60});tap({40,211});
        paint();assert(contains("EF JOHNSON") && contains("STOPPED") && contains("1/1"));
        tap(chip);tap(chip);
        tap(center(navBarItemBounds(size,5,3)));
        while (!pad(39).h) swipeUp();
        tap(center(pad(39)));
        now=schedule.began+720000;radioTick(now);runtime.step(now,sink);frame();
        assert(!schedule.running && !active);
        tap(chip);tap({size.width/2,60});tap({40,211});
        paint();assert(contains("EF JOHNSON") && contains("EXPIRED") && contains("1/1"));
        swipeUp();paint();assert(contains("UNMEASURED"));
        tap(chip);tap(chip);tap(center(navBarItemBounds(size,5,3)));
        const Point last = center(pad(34));
        tap(last);
        paint();
        assert(contains("3100") && contains("STOP") && contains("TRANSMITTING") && contains(size.width < size.height ? "STOP 12:00" : "12:00"));   // Upright, the time left is on the frame's STOP.
        assert(schedule.running && active && selected == 33);
        assert(!app.hits(size).at(chip) && !pad(profileCount - 1).h);
        swipeUp();
        assert(schedule.running && active && selected == 33);

        ++now;
        now += 1000;
        runtime.step(now, sink); // Countdown starts a redraw.
        assert(runtime.busy() && !runtime.inputReady());
        const auto stopCenter = center(pad(34));
        pointer(PointerPhase::Down, stopCenter);
        const Point shifted{stopCenter.x + 9, stopCenter.y};
        pointer(PointerPhase::Move, shifted); // Finger drift stays inside STOP.
        pointer(PointerPhase::Up, shifted);
        frame();
        assert(!schedule.running && !active);
        tap(center(pad(34)));
        now = schedule.began + 719000;
        radioTick(now);
        runtime.step(now, sink);
        frame();
        const Point stop = center(pad(34));
        pointer(PointerPhase::Down, stop);
        now += 1000;
        radioTick(now); // Auto expiry while the operator is touching the STOP pad.
        pointer(PointerPhase::Up, stop);
        frame();
        assert(!schedule.running && !active);
        paint();
        assert(contains("TRACKERS") && !contains("STOP"));

        tap(chip);
        tap({size.width / 2, 60});
        tap({40, 211}); // Last Run under Emulation
        paint();
        assert(contains("LAST RUN") && contains("EXPIRED") && contains("1/1"));
        tap(chip);
        tap({40, 115}); // From Presence to Slow.
        paint();
        assert(contains("SLOW"));
        tap(chip);
        // Slow shows a Wi-Fi family its own total before START, runs one variant per window
        // with quiet between, keeps one-tap STOP, and reports what it started.
        tap(center(navBarItemBounds(size,5,3)));
        for (unsigned step = 0; step < profileCount && pad(95).h < 44; ++step) swipeUp();
        paint();
        assert(contains("WI-FI 4:30") && contains("BLE 0:30"));
        tap(center(pad(95)));
        paint();
        assert(schedule.running && active && schedule.timing == Timing::Slow && (size.width < size.height ? contains("STOP 4:30") : contains("4:30") && contains("1/9")));   // Upright, STOP carries the time and the burst count waits for a turn.
        now = schedule.began + 15000; radioTick(now); runtime.step(now, sink); frame(); paint();
        assert(!active && contains("QUIET") && contains("STOP"));
        now = schedule.began + 30000; radioTick(now); runtime.step(now, sink); frame(); paint();
        assert(active && (contains("2/9") || size.width < size.height));
        tap(center(pad(95)));
        assert(!schedule.running && !active);
        tap(chip);tap({size.width/2,60});tap({40,211});
        paint();assert(contains("DJI") && contains("STOPPED") && contains("2/9") && contains("TX STARTED") && contains("SLOW"));
        tap(chip);tap(chip);
        tap(center(navBarItemBounds(size,5,3)));
        for (unsigned step = 0; step < profileCount && pad(95).h < 44; ++step) swipeUp();
        tap(center(pad(95)));
        for (unsigned step = 0; step <= 18; ++step) { now = schedule.began + step * 15000; radioTick(now); runtime.step(now, sink); frame(); }
        assert(!schedule.running && !active);
        tap(chip);tap({size.width/2,60});tap({40,211});
        paint();assert(contains("EXPIRED") && contains("9/9"));
        swipeUp();paint();assert(contains("WITNESS") && contains("UNMEASURED"));
        ReceiverResult family{};
        assert(ReceiverResult::parse("RESULT,1,1,0,2,9,2,9", family) && family.matched == 2 && family.witness == 9);
        family.run = testToken;
        assert(app.applyReceiverResult(family));
        paint();assert(wrapped("2/9, 2 MATCHED", {"2/9, 2", "MATCHED"}) && contains("9/9"));
        // A BLE pad started under Slow runs as Single, as before.
        tap(chip);tap(chip);
        for (unsigned step = 0; step < profileCount && pad(34).h < 44; ++step) swipeDown();
        tap(center(pad(34)));
        assert(schedule.running && schedule.timing == Timing::Single && schedule.plan().periods == 2);
        tap(center(pad(34)));
        tap(chip);
        tap({size.width / 2, 60});
        tap({40, 115}); // From Slow back to Timed.
        tap(chip);
        tap(center(pad(34)));
        now = schedule.began + 15000;
        radioTick(now);
        runtime.step(now, sink);
        frame();
        paint();
        assert(contains("QUIET") && contains("STOP") && !active);
        tap(center(pad(34)));
        assert(!schedule.running);
        tap(chip);
        tap({size.width / 2, 60});
        tap({40, 211});
        paint();
        assert(contains("STOPPED") && contains("1/6"));
        ReceiverResult parsed{};
        assert(ReceiverResult::parse("RESULT,17,1,0,5,9", parsed));
        assert(parsed.variantsHeard == 5 && parsed.variantsExpected == 9);
        assert(!ReceiverResult::parse("RESULT,17,1,3,0,9", parsed));
        assert(!ReceiverResult::parse("RESULT,17,1,0,10,9", parsed));
        assert(!ReceiverResult::parse("RESULT,4294967296,1,3", parsed));
        assert(!ReceiverResult::parse("RESULT,1,2,3", parsed));
        assert(ReceiverResult::parse("RESULT,17,1,3", parsed) && parsed.matched == -1 && parsed.witness == -1);
        assert(ReceiverResult::parse("RESULT,17,1,0,5,9,4", parsed) && parsed.matched == 4 && parsed.witness == -1);
        assert(ReceiverResult::parse("RESULT,17,1,0,5,9,,9", parsed) && parsed.matched == -1 && parsed.witness == 9);
        assert(ReceiverResult::parse("RESULT,17,2,0,0,9,0,9", parsed) && parsed.matched == 0 && parsed.witness == 9);
        assert(!ReceiverResult::parse("RESULT,17,1,0,5,9,6", parsed));     // More matched than heard.
        assert(!ReceiverResult::parse("RESULT,17,1,0,5,9,5,10", parsed));  // Witness beyond the family.
        assert(!ReceiverResult::parse("RESULT,17,1,0,5,9,5,9,1", parsed));
        assert(!ReceiverResult::parse("RESULT,17,1,3,1", parsed));
        assert(!app.applyReceiverResult({testToken-1,1,3}));

        swipeUp();
        paint();
        assert(contains("UNMEASURED"));
        assert(app.applyReceiverResult({testToken,1,3}));
        assert(!app.applyReceiverResult({testToken,2,0}));
        swipeUp();   // LOOKOUT TIER is the last of eight rows.
        paint();
        assert(contains("HIGH"));
        tap(chip);
        tap(chip);
        active = fault = true;
        app.refresh(now);
        paint();
        assert(contains("ERROR / TX ON") && contains("STOP"));
        active = false;
        app.refresh(now);
        paint();
        assert(contains("RADIO ERROR") && !pad(34).h);
        fault = false;
        app.refresh(now);
        paint();
        assert(!contains("GUIDED TEST") && !contains("TEST"));
        tap(chip);
        tap({size.width / 2, 60});
        swipeUp(); paint();
        assert(contains("GUIDED TEST"));
        tap(painter.guidedPoint);
        paint();
        assert(contains("PICK TEST") && !active);
        tap(center(navBarItemBounds(size, 5, 0)));
        tap(center(pad(2)));
        assert(schedule.running && active);
        const unsigned guidedProfile = selected;
        now = schedule.began + schedule.plan().totalMs();
        radioTick(now);
        runtime.step(now,sink);
        frame();
        paint();
        assert(contains("RESULTS"));
        swipeUp();paint();
        assert(wrapped("NO RECEIVER DATA", {"NO", "RECEIVER", "DATA"}));
        assert(app.applyReceiverResult({testToken,2,0}));
        paint();
        assert(contains("NO"));
        const auto previousRun = testToken;
        swipeUp(); paint();
        assert(contains("RUN AGAIN"));
        tap(painter.againPoint);
        assert(schedule.running && active && selected == guidedProfile && testToken != previousRun);
        tap(center(pad(2)));
        paint();
        assert(!schedule.running && contains("RESULTS"));
        assert(!app.applyReceiverResult({previousRun,1,3}));
        tap(chip);
        paint();
        assert(contains("SETTINGS") && contains("TIMING"));

    }
}
'''

app_host.run(suffix)
print("Both orientations: shared header/settings, scroll versus tap, STOP during redraw or quiet, and expiry pass.")
