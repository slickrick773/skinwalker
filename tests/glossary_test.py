"""The glossary: every pad has its entry, with its radio, its count and what Lookout's rules call it; every
entry opens by touch, reads to its end by dragging, both ways up, and nothing is shrunk or cut."""
import csv

import app_host

main = r'''
struct Words : Painter {                     // What was written, and whether any of it, under the header, had to shrink or be cut.
    std::vector<std::string> lines; std::vector<Rect> at; int scale; bool small = false;
    explicit Words(int s) : scale(s) {}
    void fill(Rect, uint16_t) override {}
    void text(Rect r, const char* s, uint16_t, int big = 1) override {
        if (!*s) return;
        lines.push_back(s); at.push_back(r);
        if (r.y >= 34 && (big < scale || int(std::strlen(s)) * 6 * big > r.w + big)) { small = true; std::printf("does not fit: %s\n", s); }
    }
    Rect find(const char* s) const {
        for (std::size_t i = 0; i < lines.size(); ++i) if (lines[i] == s) return at[i];
        return {};
    }
};
using glossary::Entry;
static const Entry* entry(const char* name) {
    const Entry* found = nullptr;
    for (unsigned p = 0; p < 2; ++p)         // PADS and MAKERS
        for (std::size_t i = 0; i < glossary::parts[p].count; ++i)
            if (!std::strcmp(glossary::parts[p].entries[i].name, name)) { assert(!found); found = glossary::parts[p].entries + i; }
    return found;
}
static bool starts(const char* text, const char* with) { return !std::strncmp(text, with, std::strlen(with)); }
// The pads that share an entry, because they are one thing on the page.
static const char* entryName(unsigned id, const char* label) {
    if (ProfilePads::adultToy(id)) return "ADULT TOYS";
    if (starts(label, "IP CAM ")) return "IP CAM";
    if (starts(label, "TATTILE ")) return "TATTILE";
    return label;
}

int main(int argc, char** argv) {
    // Every pad in every place, both radios, has an entry that says what it plays.
    struct Tally { unsigned ble = 0, wifi = 0; };
    std::vector<std::pair<std::string, Tally>> played;
    const auto tally = [&](const char* name) -> Tally& {
        for (auto& p : played) if (p.first == name) return p.second;
        played.push_back({name, {}});
        return played.back().second;
    };
    ProfilePads pads{1, 2};
    pads.toys = true;
    bool counted[profileCount + 1]{};
    const char* nameOf[profileCount + 1]{};
    for (bool vendor : {false, true}) for (unsigned c = 0; c < ProfilePads::categoryCount; ++c) {
        pads.vendorRadio = vendor; pads.category = c; pads.populate();
        for (unsigned i = 0; i < pads.count; ++i) {
            const unsigned id = pads.entries[i];
            if (id > profileCount) {
                const auto& e = ProfilePads::external[id - profileCount - 1];
                const Entry* said = entry(e.label);
                if (!said) std::printf("no entry: %s\n", e.label);
                assert(said && !std::strcmp(said->mark, starts(e.requirement, "XIAO") ? "XIAO" : e.requirement));
                tally(e.label);
                continue;
            }
            const auto* family = familyFor(id - 1);
            const char* label = groupLabel(id - 1) ? groupLabel(id - 1) : profiles[id - 1].label;
            const char* name = entryName(id, label);
            if (!entry(name)) std::printf("no entry: %s\n", label);
            assert(entry(name));
            for (unsigned k = 0; k < (family ? family->count : 1); ++k) {
                const unsigned one = family ? family->ids[k] : id;
                if (counted[one]) continue;
                counted[one] = true; nameOf[one] = entry(name)->name;
                ++(profiles[one - 1].wifiAddress ? tally(name).wifi : tally(name).ble);
            }
        }
    }
    for (const auto& p : played) {
        const auto n = p.second;
        if (!n.ble && !n.wifi) continue;
        char mark[16];
        std::snprintf(mark, sizeof mark, n.ble && n.wifi ? "BOTH %u" : n.ble ? "BLE %u" : "WI-FI %u", n.ble + n.wifi);
        if (std::strcmp(mark, entry(p.first.c_str())->mark)) std::printf("%s plays %s\n", p.first.c_str(), mark);
        assert(!std::strcmp(mark, entry(p.first.c_str())->mark));
    }
    // And no entry speaks of a pad that is not there, but for the one that opens each part.
    for (unsigned p = 0; p < 2; ++p) for (std::size_t i = 1; i < glossary::parts[p].count; ++i) {
        bool there = false;
        for (const auto& q : played) there |= q.first == glossary::parts[p].entries[i].name;
        if (!there) std::printf("no pad: %s\n", glossary::parts[p].entries[i].name);
        assert(there);
    }
    // EXPECT is what Lookout's rules give the pad's signals: "id level" pairs from bench/rules/cases.csv.
    unsigned levels = 0;
    for (int i = 1; i + 1 < argc; i += 2) {
        const unsigned id = unsigned(std::atoi(argv[i]));
        assert(id && id <= profileCount);
        if (!counted[id]) continue;
        const char* says = std::strstr(entry(nameOf[id])->says, "\nEXPECT ");
        // A pad whose signals get different levels names each of them after EXPECT; the first is the pad's own.
        const bool agrees = says && (starts(says + 8, argv[i + 1]) || std::strstr(says + 8, argv[i + 1]));
        if (!agrees) std::printf("%s, signal %u: rules say %s\n", nameOf[id], id, argv[i + 1]);
        assert(agrees);
        ++levels;
    }
    assert(levels > 200);
    for (const auto& part : glossary::parts) for (std::size_t i = 0; i < part.count; ++i) {
        const Entry& e = part.entries[i];
        for (const char* c = e.says; *c; ++c) assert(*c == '\n' || (*c >= 32 && *c < 127));
        if (std::strstr(e.says, "  ") || e.says[std::strlen(e.says) - 1] != '.') std::printf("text: %s\n", e.name);
        assert(!std::strstr(e.says, "  ") && e.says[std::strlen(e.says) - 1] == '.');
    }

    std::size_t total = 0;
    for (const Size size : {Size{320,480}, Size{480,320}}) {
        now = 0; schedule = {}; active = fault = false; selected = 0; timing = Timing::Timed;
        emulatorInput.reset();
        App app{uint8_t(size.width > size.height)};
        app.tick(0);
        const int scale = app.theme().textScale;
        assert(scale == 2);
        const auto touch = [&](Point from, int by) {     // A finger put down and moved by so much; a tap when by is 0.
            for (auto step : {std::pair<PointerPhase,int>{PointerPhase::Down, 0}, {PointerPhase::Move, by / 2}, {PointerPhase::Move, by}, {PointerPhase::Up, by}}) {
                if (!by && step.first == PointerPhase::Move) continue;
                if (const Action a = app.dispatch({step.first, {from.x, from.y + step.second}, app.generation()}, true)) app.perform(a);
            }
            app.tick(now);
        };
        const auto middle = [](Rect r) { return Point{r.x + r.w / 2, r.y + r.h / 2}; };
        const auto page = [&] { Words w(scale); app.paint(w, size, app.theme()); return w; };
        const Point chip{15, 15};
        const int foot = size.height - 12, x = size.width / 2;
        const auto tapWord = [&](const char* word) {
            for (int guard = 0; guard < 8; ++guard) {
                const Rect r = page().find(word);
                if (r.w && r.y + r.h < size.height) { touch(middle(r), 0); return; }
                touch({x, foot}, -60);
            }
            std::printf("not on the page: %s\n", word);
            assert(false);
        };
        // Menu, DEVICE, GLOSSARY.
        touch(chip, 0); tapWord("DEVICE"); tapWord("GLOSSARY");
        assert(app.route() == 3 && page().find("GLOSSARY").w);
        for (const auto& part : glossary::parts) {
            tapWord(part.name);                          // Its tab.
            assert(app.route() == 3);
            // Its list leads to every entry: tapped, the entry's name is at the top of the page, which Back leaves.
            for (std::size_t i = 0; i < part.count; ++i) {
                bool open = false;
                for (int guard = 0; guard < 200 && !open; ++guard) {
                    const auto w = page();
                    assert(!w.small);                    // Names and marks whole, at full size.
                    const Rect r = w.find(part.entries[i].name);
                    const Rect tab = w.find("TERMS");
                    if (r.w && r.y > tab.y + tab.h / 2 && r.y + r.h < size.height) { touch(middle(r), 0); open = app.route() == 4; }
                    if (!open) touch({x, foot}, -40);
                }
                if (!open) std::printf("does not open: %s\n", part.entries[i].name);
                assert(open);
                const auto w = page();
                std::size_t first = 0;
                while (first < w.lines.size() && w.at[first].y < 34) ++first;   // Past the header.
                if (w.lines[first] != part.entries[i].name) std::printf("%s opens %s\n", part.entries[i].name, w.lines[first].c_str());
                assert(w.lines[first] == part.entries[i].name);
                touch(chip, 0);
                assert(app.route() == 3);
                ++total;
            }
            // From the first entry, dragging alone reads the part to its last word.
            for (int i = 0; i < 80; ++i) touch({x, 110}, 150);
            tapWord(part.entries[0].name);
            assert(app.route() == 4);
            std::vector<std::string> seen;
            std::string before, got;
            for (int guard = 0; guard < 3000; ++guard) {
                const auto w = page();
                assert(!w.small);
                std::string all;
                std::vector<std::string> shown;
                for (std::size_t n = 0; n < w.lines.size(); ++n) {
                    all += w.lines[n] + std::to_string(w.at[n].y);
                    if (w.at[n].y >= 34) shown.push_back(w.lines[n]);
                }
                // What is new on the page is what follows its overlap with what was already read.
                std::size_t over = std::min(seen.size(), shown.size());
                while (over && !std::equal(shown.begin(), shown.begin() + std::ptrdiff_t(over), seen.end() - std::ptrdiff_t(over))) --over;
                assert(seen.empty() || over);
                seen.insert(seen.end(), shown.begin() + std::ptrdiff_t(over), shown.end());
                if (all == before) break;
                before = all;
                touch({x, foot}, -60);
            }
            for (const auto& line : seen) for (char c : line) if (c != ' ') got += c;
            for (std::size_t i = 0; i < part.count; ++i) {
                std::string want;
                for (const char* p = part.entries[i].says; const char c = *p; ++p) if (c != ' ' && c != '\n') want += c;
                if (got.find(want) == std::string::npos) std::printf("not read: %s\n", part.entries[i].name);
                assert(got.find(want) != std::string::npos);
            }
            touch(chip, 0);
            assert(app.route() == 3);
        }
        assert(!schedule.running && !active);            // Reading never starts anything.
        touch(chip, 0); assert(app.route() == 2 && page().find("DEVICE").w);
        touch(chip, 0); assert(app.route() == 1);
    }
    std::printf("glossary: %zu entries opened by touch and read to the end, upright and on its side; "
                "every pad has one, %u levels agree with the rules\n", total / 2, levels);
}
'''

LEVELS = {"Alert": "HIGH", "Warn": "MED", "Corroborate": "LOW", "Corroborate; HIGH after 10 min": "LOW, THEN HIGH"}
with (app_host.root / "bench/rules/cases.csv").open(newline="") as source:
    pairs = [x for c in csv.DictReader(source) for x in (c["profile"], LEVELS[c["rule_tier"]])]
app_host.run(main, *pairs)
