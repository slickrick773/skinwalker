// Skinwalker is free software under the GNU General Public License, version 3, with an additional permission
// under section 7 for Espressif's compiled libraries. The terms are in LICENSE and README.md.
// Part of main.cpp's single translation unit: included once from there, in order, after
// the includes and globals it uses. Moved out of main.cpp unchanged.
// The pages: pads, settings, status, last run, guided test and nodes.
#pragma once

class App final : public Application {
    enum : Action { Navigate = 1, Stop, ChangeTiming, ChangeTheme, Darker, Brighter, Rotate,
                    ChangeText, ChangeDim, ChangeGrid, ScreenTab, EmulationTab, DeviceTab, StatusPage, LowerVolume, RaiseVolume, ToggleClick, ResetDefaults, Drag, DragEnd, LastRunPage, ChangeDualRadio, GuidedTest, RunAgain, ToggleToys, NodesShortcut, NodeSwap, NodeAdd, NodesPage, NodeRun,
                    OpenCrew, CrewKey, CrewKeyEnd = CrewKey + 20, GlossaryOpen, GlossaryTab, GlossaryTabEnd = GlossaryTab + GlossaryPage::partCount,
                    GlossaryRow = GlossaryTabEnd, GlossaryRowEnd = GlossaryRow + skateboard::ReaderScreen::most, FirstPad = GlossaryRowEnd };
    static constexpr const char* timingLabels[]{"TIMED", "SINGLE", "12 MIN", "SLOW"};
    static constexpr const char* textLabels[]{"AUTO", "SMALL", "LARGE"};
    static constexpr const char* dimLabels[]{"NEVER", "30 SEC", "1 MIN", "5 MIN"};
    static constexpr uint32_t dimDelays[]{0, 30000, 60000, 300000};

    bool batterySampled = false;
    uint32_t lastBattery = 0;
    int lastLevel = -3;
    char batteryText[6]{};
    bool lastCharging = false;
    // Nodes in the header: what the Nodes page last saw. Skinwalker listens to its nodes only
    // while that page is open (the pads need the BLE radio), so this is a last sighting, not live.
    int nodesSeen = -1;            // -1: not seen since start
    int shownNodes = -2;           // what the header symbol was last built from
    bool nodesFromHome = false;
    char nodesText[6]{};
    void nodesIndicator() {
        if (nodesSeen == shownNodes) return;
        shownNodes = nodesSeen;
        if (nodesSeen < 0) std::strcpy(nodesText, "?");
        else snprintf(nodesText, sizeof nodesText, "%d/2", nodesSeen);
        const Role role = nodesSeen < 0 ? Role::Muted : nodesSeen == 2 ? Role::Success : nodesSeen ? Role::Bright : Role::Muted;
        const Action action = homeModel.indicators[0].action;
        homeModel.indicators[0] = menuModel.indicators[0] =
            StatusItem{Glyph::None, nullptr, role, Symbol::Nodes, 100, nodesText, action};
    }
    DisplaySettings displaySettings_;
    Theme theme_;
    Size size_;
    ScrollInput scroll{emulatorInput};
    ProfilePads pads{FirstPad, Stop};
    uint8_t initialRotation;
    unsigned section = 0;
    bool confirmingReset = false, resetConfirmed = false;
    char volumeText[8]{};
    SettingItem items[5] = {
        {2, "THEME", SettingKind::Choice, "", ChangeTheme},
        {3, "BRIGHTNESS", SettingKind::Step, "", Darker},
        {4, "ROTATION", SettingKind::Choice, "", Rotate},
        {5, "TEXT SIZE", SettingKind::Choice, "", ChangeText},
        {6, "DIM AFTER", SettingKind::Choice, "", ChangeDim},
    };
    SettingItem emulation[6] = {
        {1, "TIMING", SettingKind::Choice, "", ChangeTiming},
        {7, "GRID", SettingKind::Choice, "", ChangeGrid},
        {8, "LAST RUN", SettingKind::Command, "VIEW", LastRunPage},
        {9, "AXON/FLOCK/ACTION", SettingKind::Choice, "", ChangeDualRadio},
        {11, "ADULT TOYS", SettingKind::Toggle, "", ToggleToys},
        {10, "GUIDED TEST", SettingKind::Command, "OPEN", GuidedTest},
    };
    SettingItem device[6] = {
        {1,"VOLUME",SettingKind::Step,"",LowerVolume},
        {2,"KEY CLICK",SettingKind::Toggle,"",ToggleClick},
        {3,"VERSION",SettingKind::Info,firmwareVersion()},
        {4,"DEFAULTS",SettingKind::Command,"RESET",ResetDefaults},
        {5,"NODES",SettingKind::Command,"VIEW",NodesPage},
        {6,"GLOSSARY",SettingKind::Command,"OPEN",GlossaryOpen},
    };
    static constexpr unsigned nodesSection = 5, glossarySection = 6, crewSection = 7;
    char nodeState[2][32]{}, nodeTime[12]{};
    char nodeLink[24]{}, nodeAdd[16]{};
    // What a run needs is on the first screen; adding and swapping are below it.
    SettingItem nodes[7] = {
        {1,"NODE LINK",SettingKind::Info,nodeLink},
        {2,"TX CHANNEL 6",SettingKind::Info,nodeState[0]},
        {3,"TX CHANNEL 9",SettingKind::Info,nodeState[1]},
        {4,"6/9 RUN",SettingKind::Command,"WAIT",0},
        {5,"RESULT",SettingKind::Info,"NO RUN"},
        {6,"NEW NODES",SettingKind::Command,nodeAdd,0},
        {7,"CHANNELS",SettingKind::Command,"SWAP",0},
    };
    uint32_t nodesUpdated=0;
    int reportedNodeStatus=-1;
    void updateNodes(uint32_t now) {
        const auto& g=nodeController.group;
        {int seen=0;for(const auto& p:g.peers)seen+=p.fresh(now);nodesSeen=seen;}
        // The link and this handheld's network number, which its nodes carry.
        snprintf(nodeLink,sizeof nodeLink,g.network?"%s %04X":"%s",nodeController.linkLabel(),unsigned(g.network));
        for(unsigned i=0;i<2;++i){
            const auto& p=g.peers[i];
            char name[7];p.name(name);
            if(!p.seen) snprintf(nodeState[i],sizeof nodeState[i],"SEARCHING");
            else snprintf(nodeState[i],sizeof nodeState[i],"%s %s %lu:%02lu",name,p.label(now,nodekit::Group::channelOf(i)),
                          static_cast<unsigned long>(p.age(now)/60000),static_cast<unsigned long>(p.age(now)/1000%60));
        }
        const bool busy=g.phase!=nodekit::Group::Idle;
        const bool canStart=g.ready(now) && !nodeController.fault();      // Nothing new is started on a radio that would not stop.
        nodes[3].value=busy?"STOP":canStart?"START":"WAIT";
        nodes[3].action=(busy||canStart)?NodeRun:Action(0);
        const uint32_t elapsed=now-g.began;
        if(busy){
            const unsigned left=elapsed<nodekit::durationMs?(nodekit::durationMs-elapsed+999)/1000:0;
            snprintf(nodeTime,sizeof nodeTime,"%u:%02u",left/60,left%60);
        }
        // In a run the row counts down; otherwise it says how the last one ended (a run is two minutes).
        nodes[4].label=busy?"REMAINING":"RESULT";
        nodes[4].value=busy?nodeTime:g.outcome;
        nodes[6].action=!busy&&(g.peers[0].seen||g.peers[1].seen)?NodeSwap:Action(0);
        // Adding is the owner's act: for thirty seconds a node with no network is taken and
        // given this handheld's number. Otherwise such a node is only said to be near.
        if(g.adding(now))snprintf(nodeAdd,sizeof nodeAdd,"ADD 0:%02lu",static_cast<unsigned long>((nodekit::addMs-(now-g.addingSince)+999)/1000));
        else snprintf(nodeAdd,sizeof nodeAdd,"%s",g.unclaimedNear(now)?"ADD (1 NEAR)":"ADD");
        nodes[5].action=!busy&&g.network&&!g.adding(now)?NodeAdd:Action(0);
        const unsigned heard=(g.peers[0].fresh(now)?1:0) | (g.peers[1].fresh(now)?2:0);
        const int code=int(g.phase)*8+heard+4*canStart;
        if(code!=reportedNodeStatus){
            Serial.printf("NODES,heard=%u,ready=%u,result=%s\n",heard,unsigned(canStart),g.outcome);
            reportedNodeStatus=code;
        }
        nodesUpdated=now;
    }
    char memoryText[16]{}, uptimeText[24]{};
    uint64_t lastUptime = UINT64_MAX;
    MetricCard status[6] = {
        {"BATTERY","NO READING"}, {"POWER","UNKNOWN"},
        {"MEM FREE",memoryText}, {"UPTIME",uptimeText},
        {"BLE RADIO","IDLE"}, {"VERSION",firmwareVersion()},
    };
    static constexpr ControlModel noButton{"", 0, Availability::Hidden};
    DashboardModel dashboardModel{"", status, 6, {{noButton, noButton}}};
    DashboardScreen dashboard{dashboardModel};
    char windowsText[16] = "--", startedText[16] = "--";
    char heardVariants[24]{}, witnessText[12]{};
    unsigned expectedVariants = 0;
    // TX STARTED is this board's own count: distinct variants whose radio start succeeded.
    // WITNESS and LOOKOUT HEARD come from the host's receipt and stay UNMEASURED without one.
    enum : unsigned { Outcome, Fixture, TxWindows, TxStarted, TimingRow, Witness, Heard, Tier, resultRows };
    SettingItem result[resultRows] = {
        {1,"OUTCOME",SettingKind::Info,"NO RUN"}, {2,"FIXTURE",SettingKind::Info,"--"},
        {3,"TX WINDOWS",SettingKind::Info,windowsText}, {4,"TX STARTED",SettingKind::Info,startedText},
        {5,"TIMING",SettingKind::Info,"--"}, {6,"WITNESS",SettingKind::Info,"UNMEASURED"},
        {7,"LOOKOUT HEARD",SettingKind::Info,"UNMEASURED"}, {8,"LOOKOUT TIER",SettingKind::Info,"UNMEASURED"},
    };
    bool guided = false;
    bool guidedFinished = false;
    SettingItem guidedRows[7]{};
    char plannedWindows[12]{}, acceptedWindows[12]{};
    void updateGuidedRows() {
        guidedRows[0] = result[Fixture];
        guidedRows[1] = {2,"SCHEDULED WINDOWS",SettingKind::Info,plannedWindows};
        guidedRows[2] = {3,"STARTED WINDOWS",SettingKind::Info,acceptedWindows};
        guidedRows[3] = result[Heard];
        if (!receiptApplied || !std::strcmp(result[Heard].value,"UNMEASURED"))
            guidedRows[3].value = "NO RECEIVER DATA";
        guidedRows[4] = result[TxStarted];
        guidedRows[4].label = "VARIANTS STARTED";
        guidedRows[5] = result[Outcome];
        guidedRows[6] = {9,"RUN AGAIN",SettingKind::Command,"START",RunAgain};
    }
    uint32_t runToken = 0;
    bool receiptApplied = false, resultDirty = false;
    bool recording = false, requestedStop = false;
    bool returnToSettings = false;
    unsigned returnSection = 0;
    SettingsListModel settingsModel{"", items, 5};
    SettingsListScreen settingsScreen{settingsModel};
    FrameModel homeModel, menuModel;
    FrameScreen home{homeModel, pads};
    NavBarModel navModel;
    NavBarScreen categoryHome{navModel, home};
    FrameScreen menu{menuModel, settingsScreen};
    FrameScreen statusPage{menuModel, dashboard};
    GlossaryPage glossary{GlossaryRow};
    FrameScreen glossaryPage{menuModel, glossary};
    // The crew's number pad, as Lookout has it: six taps on the name on the landing page open it, and
    // nothing on a page says so. A code adds a theme to THEME and puts it on; 0000 hides them again.
    char crewEntry[9]{};
    bool crewShift = false;
    KeyboardModel crewKeys{crewEntry, "CODE", false, true, false, false, CrewKey};
    KeyboardScreen crewPad{crewKeys};
    FrameScreen crewPage{menuModel, crewPad};
    uint8_t nameTaps = 0;
    uint32_t nameTapAt = 0;
    void crewTyped() {
        int found = -1;
        const uint64_t typed = veil::number(crewEntry);
        for (std::size_t i = 0; i < crewCodes.size(); ++i) if (typed == crewCodes[i]) found = static_cast<int>(i);
        const bool hide = typed == crewHide;
        crewEntry[0] = 0;
        if (found < 0 && !hide) { crewKeys.hint = "NOT A CODE"; return; }
        auto& values = displaySettings_;
        if (hide) { values.crew = values.crewMore = 0; if (!themeOpen(values.theme, 0)) values.theme = signalTrailIndex; }
        else { values.crew |= static_cast<uint8_t>(1u << found); values.crewMore |= static_cast<uint8_t>(1u << found >> 8); values.theme = static_cast<uint8_t>(crewTheme(static_cast<std::size_t>(found))); }
        settingsOpen = false;
        settingsDirty = true;
        updateSettings();
    }
    bool settingsOpen = false, settingsDirty = false;
    int pendingOffset = 0;
    char countdown[16]{}, cycle[12]{}, brightness[8]{}, stopText[24]{};

    // The part of a menu page that is dragged: the glossary has its own, the rest are the settings list.
    bool inGlossary() const { return settingsOpen && section == glossarySection; }
    Rect menuViewport(Size content) const {
        Rect r = inGlossary() ? glossary.viewport(content) : settingsScreen.layout(content).viewport;
        r.y += frameLayout(size_, menuModel).content.y;
        return r;
    }
    int menuOffset() const { return inGlossary() ? glossary.offset() : settingsModel.scrollOffset; }
    int menuLimit(Size content) const { return inGlossary() ? glossary.limit(content, theme_.textScale) : settingsScreen.scrollLimit(content); }
    void menuScroll(int offset, Size content) {
        if (inGlossary()) glossary.place(offset, content, theme_.textScale);
        else settingsModel.scrollOffset = std::clamp(offset, 0, settingsScreen.scrollLimit(content));
    }
    bool usesTrail() const { return displaySettings_.theme == signalTrailIndex; }
    bool showNav() const { return !settingsOpen && (usesTrail() || !homeModel.hasFooter()); }
    Size pageSize(Size size) const {
        return settingsOpen ? menu.contentSize(size) : home.contentSize(showNav() ? navBarContent(size) : size);
    }
    const Screen& screen() const {
        if (settingsOpen && section == 3) return statusPage;
        if (settingsOpen && section == crewSection) return crewPage;
        if (inGlossary()) return glossaryPage;
        if (showNav()) return categoryHome;
        return settingsOpen ? menu : home;
    }

    void updateSettings() {
        theme_ = sized(*skinwalkerThemes[displaySettings_.theme].theme, size_);
        if (displaySettings_.textSize) theme_.textScale = displaySettings_.textSize;
        settingsModel.textScale = theme_.textScale;   // rows are measured at the size they are drawn
        emulation[3].value = pads.vendorRadio ? "WI-FI" : "BLE";
        emulation[4].on = pads.toys;
        emulation[1].value = pads.individual ? "SIGNATURES" : "FAMILIES";
        emulation[0].value = timingLabels[static_cast<unsigned>(timing)];
        items[0].value = themeLabel(displaySettings_.theme);
        snprintf(brightness, sizeof brightness, "%u%%", static_cast<unsigned>(displaySettings_.brightness));
        items[1].value = brightness;
        items[2].value = displaySettings_.rotation ? "LANDSCAPE" : "PORTRAIT";
        items[3].value = textLabels[displaySettings_.textSize];
        items[4].value = dimLabels[displaySettings_.dim];
        snprintf(volumeText, sizeof volumeText, "%u%%", unsigned(displaySettings_.volume));
        device[0].value = volumeText;
        device[1].on = displaySettings_.keyClick;
        device[3].value = confirmingReset ? "SURE?" : "RESET";
    }
    void selectSection(unsigned next) {
        section = next;
        confirmingReset = false;
        menuModel.title = section == crewSection ? "CREW" : section == 4 ? "LAST RUN" : section == 3 ? "STATUS" : "SETTINGS";
        menuModel.tabCount = section >= 3 ? 0 : 3;
        menuModel.tab = section;
        menuModel.tabs = {{{"SCREEN",ScreenTab},{"SIGNALS",EmulationTab},{"DEVICE",DeviceTab}}};
        if (section == glossarySection) {
            menuModel.title = glossary.title();
            menuModel.tabCount = glossary.reading() ? 0 : GlossaryPage::partCount;
            menuModel.tab = glossary.part();
            for (std::size_t i = 0; i < GlossaryPage::partCount; ++i)
                menuModel.tabs[i] = {glossary::parts[i].name, static_cast<Action>(GlossaryTab + i)};
        }
        settingsModel.items = section == 4 ? result : section == 0 ? items : section == 1 ? emulation : device;
        settingsModel.count = section == 4 ? resultRows : section == 1 ? std::size(emulation) : section == 0 ? std::size(items) : std::size(device);
        menuModel.primary = {nullptr, 0};
        if (section == nodesSection) {
            updateNodes(millis());
            menuModel.title = "NODES";
            settingsModel.items = nodes;
            settingsModel.count = std::size(nodes);
        }
        if (guided && section == 4) {
            updateGuidedRows();
            menuModel.title = "RESULTS";
            settingsModel.items = guidedRows;
            settingsModel.count = 7;
        }
        settingsModel.scrollOffset = 0;
        updateSettings();
    }

public:
    explicit App(uint8_t rotation)
        : initialRotation(rotation), displaySettings_{signalTrailIndex, 80, 0, rotation, 2}, size_(rotation ? Size{480, 320} : Size{320, 480}) {
        homeModel.title = "SKINWALKER";
        navModel.count = ProfilePads::categoryCount;
        navModel.selected = pads.category;
        for (unsigned i = 0; i < navModel.count; ++i) {
            const auto& category = ProfilePads::categories[i];
            navModel.items[i] = {category.label, static_cast<Action>(FirstPad + profileCount + i),
                                 "", Role::Count, category.glyph};
        }
        selectSection(0);
        menuModel.back = true;
        menuModel.navigate = Navigate;
        updateSettings();
    }

    // USB bench: START,<profile id>,<timing>[,<channel>] runs that one signal on its own, as
    // its pad does with its family opened; STOP ends it. A Wi-Fi signal goes out on `channel`
    // (a pad's always on 1); a BLE one takes channel 1 only. Nothing else differs from a tap.
    // Refused, with the reason, while a run is on, the radio is not ready or in error, the
    // Nodes page holds the radio, or a guided test is open, and for a channel the fixture may
    // not use. Null when started.
    // A Wi-Fi start that failed with the radio confirmed off (startRefused) is not lasting
    // here: the fault is cleared and the reason is "start", so the bench can try another case
    // without a restart. Any other fault still needs one.
    static constexpr const char* startFailed = "start";
    const char* benchStart(unsigned id, Timing mode, uint32_t now, unsigned channel = 1) {
        if (schedule.running || active) return "busy";
        if (fault && startRefused) fault = startRefused = false;
        if (!radioReady || fault || nodeController.fault()) return "radio";
        if (nodeController.enabled()) return "nodes";
        if (guided) return "guided";
        std::size_t index = 0;
        while (index < profileCount && profiles[index].id != id) ++index;
        if (index == profileCount) return "profile";
        if (!fixtureChannelAllowed(channel) || (channel != 1 && !profiles[index].wifiAddress)) return "channel";
        settingsOpen = false;
        beginRun(index, true, mode, now, static_cast<uint8_t>(channel));
        radioTick(now);
        if (fault && startRefused) {
            fault = startRefused = false;
            return startFailed;
        }
        return fault ? "radio" : nullptr;
    }
    // Whether the radio is still on after the stop was applied.
    bool benchStop(uint32_t now) {
        requestedStop = schedule.running && schedule.phase(now) != Schedule::idlePhase;
        schedule.stop();
        radioTick(now);
        return active;
    }

    // The Nodes page's 6/9 RUN row: START when idle, STOP otherwise. A tap and the USB bench
    // both come here.
    void nodeRun(uint32_t now) {
        if (nodeController.group.phase != nodekit::Group::Idle) nodeController.group.stop(now);
        else if (!nodeController.fault()) nodeController.group.start(now,newRunToken());
        nodeController.tick();
        updateNodes(now);
    }
    // USB bench (bench/scenario): NODES,START and NODES,STOP do what a tap on 6/9 RUN does, and
    // only when that tap would: the Nodes page open, START shown (both nodes idle on their
    // channels) or a run on. Null when done, else the reason.
    const char* benchNodes(bool start, uint32_t now) {
        const auto& g = nodeController.group;
        if (!nodeController.enabled()) return "page";
        if (start && g.phase != nodekit::Group::Idle) return "busy";
        if (start && nodeController.fault()) return "radio";
        if (start && !g.ready(now)) return "ready";
        if (!start && g.phase == nodekit::Group::Idle) return "idle";
        if (!start && g.phase == nodekit::Group::Stopping) return "stopping";
        nodeRun(now);
        return start && g.phase != nodekit::Group::Starting ? "start" : nullptr;
    }

    bool applyReceiverResult(const ReceiverResult& receipt) {
        if (!runToken || recording || schedule.running || active || receipt.run != runToken || receiptApplied)
            return false;
        static constexpr const char* heard[]{"UNMEASURED", "YES", "NO"};
        static constexpr const char* severity[]{"UNMEASURED", "LOW", "MEDIUM", "HIGH"};
        if (receipt.heard > 2 || receipt.severity > 3 || (receipt.severity && receipt.heard != 1))
            return false;
        if (receipt.variantsExpected) {
            if (receipt.variantsExpected != expectedVariants || receipt.variantsHeard > expectedVariants ||
                receipt.heard != (receipt.variantsHeard ? 1u : 2u) ||
                receipt.matched > int(receipt.variantsHeard) || receipt.witness > int(expectedVariants)) return false;
            if (receipt.matched >= 0)
                snprintf(heardVariants, sizeof heardVariants, "%u/%u, %d MATCHED", receipt.variantsHeard, expectedVariants, receipt.matched);
            else snprintf(heardVariants, sizeof heardVariants, "%u/%u", receipt.variantsHeard, expectedVariants);
            result[Heard].value = heardVariants;
            if (receipt.witness >= 0) {
                snprintf(witnessText, sizeof witnessText, "%d/%u", receipt.witness, expectedVariants);
                result[Witness].value = witnessText;
            }
        } else {
            result[Heard].value = heard[receipt.heard];
        }
        result[Tier].value = severity[receipt.severity];
        receiptApplied = resultDirty = true;
        if (guided) updateGuidedRows();
        return true;
    }

    void loadSettings(const DisplaySettings& settings) {
        if (!settings.valid()) return;
        displaySettings_ = settings;
        if (!themeOpen(displaySettings_.theme, displaySettings_.opened())) displaySettings_.theme = signalTrailIndex;   // A theme nobody opened is not put on.
        timing = static_cast<Timing>(settings.mode);
        pads.individual = settings.individual;
        pads.vendorRadio = settings.vendorRadio;
        pads.toys = settings.toys;
        pads.populate();
        updateSettings();
    }
    bool saveFault = false;
    const DisplaySettings& displaySettings() const { return displaySettings_; }
    bool takeSettingsReset() {
        const bool reset = resetConfirmed;
        resetConfirmed = false;
        return reset;
    }
    bool takeSettingsChange() {
        const bool changed = settingsDirty;
        settingsDirty = false;
        return changed;
    }
    uint32_t dimAfterMs() const { return dimDelays[displaySettings_.dim]; }

    void sampleDuringGridPaint(void (*sample)()) { pads.sampleTouch = sample; }
    const Theme& theme() const override { return theme_; }
    uint32_t generation() const override { return emulatorInput.generation(); }
    void paint(Painter& painter, Size size, const Theme& theme) const override {
        if (!usesTrail() || settingsOpen) {
            screen().paint(painter, size, theme);
            return;
        }
        const auto content = navBarContent(size);
        home.paint(painter, content, theme);
        if (!homeModel.back) {                  // A page has its name there instead.
            auto title = frameLayout(content, homeModel, theme.textScale).title;
            title.h -= 1; // Preserve the header divider and adjacent shortcuts.
            painter.fill(title, theme.panel);   // the header's own colour, so the name sits on the bar
            trailArt::draw(painter, title, trailArt::wordmark, theme.panel, theme.accent);
        }
        trailArt::footer(painter, size, navModel, theme);
    }
    HitList hits(Size size) const override { return usesTrail() && !settingsOpen && pads.canStop ? home.hits(navBarContent(size)) : screen().hits(size); }

    uint32_t route() const override { return !settingsOpen ? 1 : !inGlossary() ? 2 : glossary.reading() ? 4 : 3; }
    bool priority(Point point) const override {
        return pads.canStop && hits(size_).at(point) == Stop;
    }

    Action dispatch(PointerEvent event, bool ready) override {
        const auto targets = hits(size_);
        if (event.phase == PointerPhase::Down) {
            const bool onName = !settingsOpen && !pads.canStop && !homeModel.back &&
                contains(frameLayout(showNav() ? navBarContent(size_) : size_, homeModel, theme_.textScale).title, event.point.x, event.point.y);
            if (onName) {
                const uint32_t at = millis();
                nameTaps = nameTaps && at - nameTapAt <= 1200 ? nameTaps + 1 : 1;
                nameTapAt = at;
                if (nameTaps >= 6 && event.generation == emulatorInput.generation()) { nameTaps = 0; return OpenCrew; }
            } else nameTaps = 0;
        }
        if (settingsOpen && (section == 3 || section == crewSection)) return emulatorInput.dispatch(event, targets, ready);
        // The running grid is locked. Finger drift inside its STOP square
        // must not turn a tap into a scroll cancellation.
        if (!settingsOpen && pads.canStop)
            return emulatorInput.dispatch(event, targets, true);
        const auto content = pageSize(size_);
        const auto grid = pads.layout(content);
        const auto viewport = settingsOpen ? menuViewport(content) : grid.viewport;
        const auto interaction = scroll.dispatch(event, targets,
            viewport,
            settingsOpen ? menuOffset() : pads.offset,
            settingsOpen ? menuLimit(content) : grid.limit, ready);
        if (!interaction.scrolling) return interaction.action;
        pendingOffset = interaction.offset;
        return interaction.finished ? DragEnd : Drag;
    }

    bool liveScroll(Action action) const override { return action == Drag || action == DragEnd; }

    Repaint perform(Action action) override {
        if (liveScroll(action)) {
            if (!settingsOpen && (schedule.running || active)) return {};
            const auto content = pageSize(size_);
            const auto grid = pads.layout(content);
            Rect viewport = grid.viewport;
            viewport.w = size_.width;
            viewport.x = 0;
            if (settingsOpen) {
                menuScroll(pendingOffset, content);
                viewport = menuViewport(content);
                viewport.x = 0;
                viewport.w = size_.width;
            } else {
                pads.offset = std::clamp(pendingOffset, 0, grid.limit);
            }
            if (action == DragEnd) {
                emulatorInput.reset();
                if (!settingsOpen && grid.limit)
                    Serial.printf("EMU,grid_offset=%d,grid_limit=%d\n", pads.offset, grid.limit);
            }
            return {viewport};
        }

        const auto now = millis();
        const bool idle = !schedule.running && !active;
        if (nodeController.enabled()) {
            if (action == NodeAdd) {
                nodeController.group.openAdding(now);
                updateNodes(now);
                return {};
            }
            if (action == NodeSwap && nodeController.group.swap()) {
                updateNodes(now);
                return {};
            }
            if (action == NodeRun) {
                nodeRun(now);
                return {};
            }
            if (nodeController.group.phase != nodekit::Group::Idle) return {};
            if (action == Navigate || action == StatusPage) nodeController.leave();
        }
        if (action == OpenCrew) {
            if (idle && !settingsOpen) { settingsOpen = true; crewEntry[0] = 0; crewKeys.hint = "CODE"; selectSection(crewSection); }
        } else if (settingsOpen && section == crewSection && action >= CrewKey && action < CrewKeyEnd) {
            if (keyboardEdit(crewKeys, crewShift, crewEntry, sizeof crewEntry, action) == KeyEdit::Accept) crewTyped();
        } else if (action == RunAgain && guided && settingsOpen && section == 4 && idle && radioReady && !fault) {
            settingsOpen = false;
            action = FirstPad + selected;
        }
        if (settingsOpen && section == 1 && !guided && idle && action == GuidedTest) {
            settingsOpen = false;
            guided = true;
        } else if (action == Stop) {
            requestedStop = schedule.running && schedule.phase(now) != Schedule::idlePhase;
            schedule.stop();
        } else if (!settingsOpen && idle && action >= FirstPad + profileCount &&
                   action < FirstPad + profileCount + ProfilePads::categoryCount) {
            navModel.selected = pads.category = action - FirstPad - profileCount;
            pads.opened = 0;
            pads.populate();
        } else if (!settingsOpen && idle && action >= pads.openAction(0) && action < pads.openAction(profileCount)) {
            pads.open(profiles[action - pads.openAction(0)].id);
            Serial.printf("EMU,opened=%u\n", pads.opened);
        } else if (!settingsOpen && idle && pads.opened && action == Navigate) {
            pads.close(pageSize(size_));
            Serial.printf("EMU,opened=0\n");
        } else if (action == Navigate && idle) {
            if (guided) {
                guided = false;
                settingsOpen = true;
                selectSection(1);
            } else if (inGlossary()) {
                if (glossary.reading()) { glossary.list(); selectSection(glossarySection); }
                else selectSection(2);
            } else if (settingsOpen && section == 4) selectSection(1);
            else if (settingsOpen && section == nodesSection) {
                if (nodesFromHome) settingsOpen = false;
                else selectSection(2);
                nodesFromHome = false;
            }
            else if (settingsOpen && section == 3 && returnToSettings) {
                if(returnSection==nodesSection)nodeController.enter();
                selectSection(returnSection);
            }
            else {
                settingsOpen = !settingsOpen;
                if (settingsOpen) selectSection(0);
            }
        } else if (idle && action == StatusPage && (!settingsOpen || section != 3)) {
            returnToSettings = settingsOpen;
            returnSection = section;
            settingsOpen = true;
            selectSection(3);
        } else if (idle && action == NodesShortcut && !nodeController.enabled()) {
            nodesFromHome = !settingsOpen;
            settingsOpen = true;
            nodeController.enter();
            selectSection(nodesSection);
        } else if (idle && settingsOpen && section == 2 && action == NodesPage) {
            nodesFromHome = false;
            nodeController.enter();
            selectSection(nodesSection);
        } else if (idle && settingsOpen && section == 2 && action == GlossaryOpen) {
            selectSection(glossarySection);
        } else if (inGlossary() && !glossary.reading() && action >= GlossaryTab && action < GlossaryTabEnd) {
            glossary.choose(action - GlossaryTab);
            selectSection(glossarySection);
        } else if (inGlossary() && !glossary.reading() && action >= GlossaryRow && action < GlossaryRowEnd) {
            // Reading has no tabs, so the page is taller than the list: measured for the room it will have.
            menuModel.tabCount = 0;
            glossary.read(glossary.entryAt(action), menu.contentSize(size_), theme_.textScale);
            selectSection(glossarySection);
        } else if (idle && settingsOpen && section == 1 && action == LastRunPage) {
            selectSection(4);
        } else if (idle && settingsOpen && action >= ScreenTab && action <= DeviceTab) {
            selectSection(action - ScreenTab);
        } else if (!settingsOpen && idle && radioReady && !fault &&
                   action >= FirstPad && action < FirstPad + profileCount) {
            beginRun(action - FirstPad, pads.single(), timing, now);
        } else if (settingsOpen && idle) {
            changeSetting(action);
        }
        if (displaySettings_.keyClick || action == LowerVolume || action == RaiseVolume) clickSound(displaySettings_.volume);
        radioTick(now);
        refresh(millis());
        emulatorInput.reset();
        return {};
    }

    void resized(Size size) override {
        size_ = size;
        pads.offset = std::min(pads.offset, pads.layout(home.contentSize(navBarContent(size_))).limit);
        settingsModel.scrollOffset = std::min(settingsModel.scrollOffset, settingsScreen.scrollLimit(menu.contentSize(size_)));
        updateSettings();
        if (inGlossary()) menuScroll(glossary.offset(), menu.contentSize(size_));
        emulatorInput.reset();
    }

    bool tick(uint32_t now) override {
        bool changed = refresh(now);
        if(nodeController.enabled() && now-nodesUpdated>=1000){updateNodes(now);changed=true;}
        changed |= resultDirty && settingsOpen && section == 4;
        resultDirty = false;
        const bool showingStatus = settingsOpen && section == 3;
        if (!batterySampled || now - lastBattery >= (showingStatus ? 1000u : 10000u)) {
            batterySampled = true;
            lastBattery = now;
            const int value = batteryReading();
            const bool charging = value >= 0 && batteryCharging();
            if (value != lastLevel || charging != lastCharging) {
                lastLevel = value;
                lastCharging = charging;
                if (value >= 0) snprintf(batteryText, sizeof batteryText, "%d%%", value);
                // Coloured by level as Lookout's is: red at 15 % or under, amber at 30 % or under.
                const Role level = value < 0 ? Role::Muted : value <= 15 ? Role::Danger : value <= 30 ? Role::Warning : Role::Success;
                const StatusItem indicator{Glyph::None, nullptr, level,
                    charging ? Symbol::BatteryCharging : Symbol::Battery, static_cast<uint8_t>(std::max(0, value)),
                    value >= 0 ? batteryText : value == -2 ? "USB" : "?", pads.canStop ? Action(0) : Action(StatusPage)};
                homeModel.indicators[1] = menuModel.indicators[1] = indicator;

                changed = true;
            }
            status[0].value = batteryState(lastLevel, batteryText);
            status[1].value = powerState();
            changed |= showingStatus;
        }
        if (showingStatus) {
            const auto seconds = uptimeSeconds();
            if (seconds != lastUptime) {
                lastUptime = seconds;
                snprintf(uptimeText, sizeof uptimeText, "%llu:%02u:%02u",
                         static_cast<unsigned long long>(seconds / 3600),
                         unsigned(seconds / 60 % 60), unsigned(seconds % 60));
                snprintf(memoryText, sizeof memoryText, "%u KB", freeMemoryKb());
                changed = true;
            }
        }
        return changed;
    }

    bool refresh(uint32_t now) {
        if (recording && !schedule.running) {
            recording = false;
            Serial.printf("RUN,end=%lu,fault=%u\n", static_cast<unsigned long>(runToken), unsigned(fault));
            const char* family = schedule.individual ? nullptr : groupLabel(selected);
            result[Fixture].value = family ? family : profiles[selected].label;
            result[Outcome].value = fault ? "RADIO ERROR" : requestedStop ? "STOPPED" : "EXPIRED";
            const unsigned planned = (schedule.plan().periods + 1) / 2;
            snprintf(plannedWindows, sizeof plannedWindows, "%u", planned);
            snprintf(acceptedWindows, sizeof acceptedWindows, "%u", schedule.startedWindows);
            guidedFinished = guided;
            snprintf(windowsText, sizeof windowsText, "%u/%u", schedule.startedWindows, planned);
            snprintf(startedText, sizeof startedText, "%u/%u", schedule.variantsStarted(), expectedVariants);
            result[TimingRow].value = timingLabels[static_cast<unsigned>(schedule.timing)];
        }
        const bool canStop = schedule.running || active;
        const bool openResults = guidedFinished && !canStop;
        if (openResults) {
            guidedFinished = false;
            settingsOpen = true;
            selectSection(4);
            emulatorInput.reset();
        }
        // The node link's radio would not stop sending when NODES was left. That page said RADIO FAULT and no other
        // did, so leaving it hid the fault and a pad could be started over it. It is
        // said here too, in the same words, and nothing starts until the radio has confirmed it is off the air: the
        // controller asks it again every tick.
        const bool linkFault = nodeController.fault();
        const bool canStart = !canStop && radioReady && !fault && !linkFault;
        const char* state = fault ? (active ? "ERROR / TX ON" : "RADIO ERROR")
            : linkFault ? "RADIO FAULT"
            : !radioReady ? "NOT READY" : active ? "TRANSMITTING" : schedule.running ? "QUIET" : "IDLE";
        const Timing mode = schedule.running ? schedule.timing : timing;
        const auto plan = schedule.running ? schedule.plan() : scenario(mode);
        // The total every pad shows before START. Under Slow a Wi-Fi family shows its own.
        pads.duration = scenario(timing).totalMs() / 1000;
        pads.slow = timing == Timing::Slow;
        const auto phase = schedule.phase(now);
        char timeText[sizeof countdown];
        char cycleText[sizeof cycle];
        const unsigned long seconds = canStop ? schedule.runRemaining(now) : plan.totalMs() / 1000;
        snprintf(timeText, sizeof timeText, "%lu:%02lu", seconds / 60, seconds % 60);
        snprintf(cycleText, sizeof cycleText, "%u/%u",
                 phase == Schedule::idlePhase ? 0 : phase / 2 + 1, (plan.periods + 1) / 2);
        const char* detail = canStop ? cycle : timingLabels[static_cast<unsigned>(mode)];
        const bool storage = saveFault && !canStop && !fault && !linkFault && radioReady;
        const bool showStatus = canStop || fault || linkFault || !radioReady || storage;
        const char* footer = storage ? "SAVE FAULT" : state;
        const auto variant = !active || schedule.individual || !groupLabel(selected) ? profileCount
            : schedule.timing == Timing::Slow ? familyVariant(selected, schedule.slowVariant(now))
            : transmissionProfile(selected, now - schedule.began);
        const bool changed = openResults || pads.variant != variant || pads.canStop != canStop || pads.canStart != canStart ||
            (showStatus != homeModel.hasFooter()) ||
            (showStatus && (homeModel.status[0].text != footer || homeModel.status[1].text != detail)) ||
            std::strcmp(countdown, timeText) || (canStop && std::strcmp(cycle, cycleText));
        if (pads.canStop != canStop || pads.canStart != canStart) emulatorInput.reset();
        const bool starting = canStop && !pads.canStop;
        if (starting) settingsOpen = false;
        pads.variant = variant;
        pads.canStart = canStart;
        pads.canStop = canStop;
        homeModel.navigate = canStop ? 0 : Navigate;
        // STOP whatever page the run was started from. The running pad says STOP too, but a run started over USB
        // (the bench's START) from a page that does not hold its pad had no STOP to touch at all: 311 of 318
        // starts from the landing page. This one is the frame's own button, beside
        // the status line, there for as long as anything is running.
        homeModel.primary = canStop ? ControlModel{"STOP", Stop} : ControlModel{nullptr, 0};   // Upright: see below.
        homeModel.primaryRole = Role::Danger;
        // An opened family is a page of its own: its name, and the arrow back to the pads.
        homeModel.title = pads.opened ? groupLabel(pads.opened - 1) : guided ? (canStop ? "GUIDED TEST" : "PICK TEST") : "SKINWALKER";
        homeModel.back = guided || pads.opened;
        homeModel.chipScale = homeModel.back ? 0 : 3;       // The menu mark at Lookout's size on its landing page.
        if (guided && section == 4) guidedRows[6].action = canStart ? RunAgain : Action(0);
        const Action shortcut = canStop || guided ? 0 : StatusPage;
        homeModel.indicators[1].action = menuModel.indicators[1].action = shortcut;
        homeModel.indicators[0].action = menuModel.indicators[0].action =
            canStop || guided || nodeController.enabled() ? Action(0) : NodesShortcut;
        nodesIndicator();
        status[4].label = profiles[selected].wifiAddress ? "WI-FI RADIO" : "BLE RADIO";
        status[4].value = state;
        std::strcpy(countdown, timeText);
        std::strcpy(cycle, cycleText);
        homeModel.status[0] = {Glyph::None, footer, storage || fault ? Role::Danger : active ? Role::Success : Role::Bright};
        homeModel.status[1] = {Glyph::None, detail, Role::Muted};
        homeModel.status[2] = {Glyph::None, countdown, Role::Bright};
        // Upright there is no room for all three beside STOP at full size, and nothing here is drawn smaller: the
        // time left goes on the button, and which burst it is waits for the page to be turned.
        if (canStop && size_.width < size_.height) {
            snprintf(stopText, sizeof stopText, "STOP %s", countdown);
            homeModel.primary.label = stopText;
            homeModel.status[1] = homeModel.status[2] = {};
        }
        if (!showStatus) homeModel.status = {};
        if (starting) pads.keepVisible(pageSize(size_));
        return changed;
    }

private:
    // Start the profile at `index`: from its pad, or from the USB bench command.
    void beginRun(std::size_t index, bool individual, Timing mode, uint32_t now, uint8_t channel = 1) {
        if (nodeController.fault()) return;      // The node link's radio has not confirmed it stopped: nothing is started over it.
        selected = index;
        fixtureChannel = channel;
        pads.selected = selected;
        schedule.individual = individual;
        // Slow is for a Wi-Fi family; anything else started under it runs as Single.
        const unsigned slow = mode == Timing::Slow && !individual ? slowVariants(selected) : 0;
        schedule.start(now, mode == Timing::Slow && !slow ? Timing::Single : mode, slow);
        runToken = newRunToken();
        const auto* family = individual ? nullptr : familyFor(selected);
        expectedVariants = family ? family->count : 1;
        receiptApplied = false;
        result[Witness].value = result[Heard].value = result[Tier].value = "UNMEASURED";
        Serial.printf("RUN,begin=%lu,profile=%u,individual=%u\n",
                      static_cast<unsigned long>(runToken), profiles[selected].id, unsigned(individual));
        guidedFinished = false;
        recording = true;
        requestedStop = false;
        Serial.printf("EMU,profile=%u,timing=%u,duration_ms=%lu\n", profiles[selected].id,
                      static_cast<unsigned>(schedule.timing), static_cast<unsigned long>(schedule.plan().totalMs()));
    }

    void changeSetting(Action action) {
        auto& values = displaySettings_;
        if (action != ResetDefaults) confirmingReset = false;
        switch (action) {
        case ChangeTiming:
            timing = static_cast<Timing>((static_cast<unsigned>(timing) + 1) % timingCount);
            break;
        case ChangeTheme: do values.theme = (values.theme + 1) % skinwalkerThemes.size(); while (!themeOpen(values.theme, values.opened())); break;
        case Darker: values.brightness = std::max(10, values.brightness - 10); break;
        case Brighter: values.brightness = std::min(100, values.brightness + 10); break;
        case Rotate: values.rotation ^= 1; break;
        case ChangeText: values.textSize = (values.textSize + 1) % 3; break;
        case LowerVolume: values.volume = std::max(0, values.volume - 10); break;
        case RaiseVolume: values.volume = std::min(100, values.volume + 10); break;
        case ToggleClick: values.keyClick ^= 1; break;
        case ResetDefaults:
            if (!confirmingReset) { confirmingReset = true; updateSettings(); return; }
            { DisplaySettings fresh{signalTrailIndex,80,0,initialRotation,2}; fresh.crew = values.crew; fresh.crewMore = values.crewMore; loadSettings(fresh); }   // The crew's themes stay, as on Lookout.
            resetConfirmed = true;
            nodeController.renew();        // Only where the kept network could not be read: the owner has now said to replace it.
            confirmingReset = false;
            break;
        case ChangeDualRadio: pads.vendorRadio = !pads.vendorRadio; pads.opened = 0; pads.populate(); break;
        case ToggleToys: pads.toys = !pads.toys; pads.opened = 0; pads.populate(); break;
        case ChangeGrid: pads.individual = !pads.individual; pads.opened = 0; pads.populate(); break;
        case ChangeDim: values.dim = (values.dim + 1) % 4; break;
        default: return;
        }
        values.mode = static_cast<uint8_t>(timing);
        values.individual = pads.individual;
        values.vendorRadio = pads.vendorRadio;
        values.toys = pads.toys;
        settingsDirty = true;
        updateSettings();
    }
};
