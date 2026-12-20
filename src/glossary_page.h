#pragma once
// GLOSSARY: what the pads play, what the words on the screens mean, whose gear it is, and some tales.
// Nothing here is live; it is for reading. The words are in glossary_text.h. A tab for each part, a
// list that is dragged, and a tap on a row opens the part's one long page at that entry.
#include "glossary_text.h"
#include "skateboard/presentation.h"
#include "skateboard/reader.h"

class GlossaryPage final : public skateboard::Screen {
public:
    static constexpr std::size_t partCount = glossary::parts.size(), maxRows = 12;
    explicit GlossaryPage(skateboard::Action row) : row_(row) {}

    bool reading() const { return reading_; }
    std::size_t part() const { return part_; }
    const skateboard::ReaderPart& shown() const { return glossary::parts[part_]; }
    const char* title() const { return reading_ ? shown().name : "GLOSSARY"; }

    void choose(std::size_t part) { if (part < partCount) part_ = part; }   // Each part keeps its own place in its list.
    // The entry goes to the top of the page. `size` is the room the page will have while reading.
    void read(std::size_t entry, skateboard::Size size, int scale) {
        reading_ = true;
        page_ = reader_.start(shown(), entry, size, scale);
        place(page_, size, scale);
    }
    void list() { reading_ = false; }

    skateboard::Rect viewport(skateboard::Size size) const {
        return reading_ ? reader_.viewport(size) : skateboard::scrollingListLayout(size, shown().count, 0, false).viewport;
    }
    int limit(skateboard::Size size, int scale) const {
        return reading_ ? reader_.limit(shown(), size, scale) : skateboard::listScrollLimit(size, shown().count, false);
    }
    int offset() const { return reading_ ? page_ : lists_[part_]; }
    void place(int offset, skateboard::Size size, int scale) {
        int& at = reading_ ? page_ : lists_[part_];
        at = std::clamp(offset, 0, limit(size, scale));
        if (reading_) reader_.show(shown(), page_);
    }
    // Which entry a row's action stands for.
    std::size_t entryAt(skateboard::Action action) const { return action - row_; }

    void paint(skateboard::Painter& p, skateboard::Size size, const skateboard::Theme& t) const override {
        if (reading_) reader_.paint(p, size, t);
        else skateboard::ListScreen(list(size)).paint(p, size, t);
    }
    skateboard::HitList hits(skateboard::Size size) const override {
        return reading_ ? skateboard::HitList{} : skateboard::ListScreen(list(size)).hits(size);
    }

private:
    // The part's list, with only the rows that are in sight.
    const skateboard::ListModel& list(skateboard::Size size) const {
        const auto window = skateboard::listWindow(size, shown().count, lists_[part_], false);
        for (std::size_t i = 0; i < window.count; ++i) {
            const auto& entry = shown().entries[window.first + i];
            auto& row = rows_[i];
            row = {skateboard::ItemId(window.first + i + 1), entry.name, entry.mark, row_ + skateboard::Action(window.first + i)};
            row.valueRole = skateboard::Role::Muted;
        }
        list_ = {"", rows_.data(), shown().count, 0, 0, {}, lists_[part_], window.first, window.count};
        for (auto& control : list_.footer) control.state = skateboard::Availability::Hidden;
        return list_;
    }
    const skateboard::Action row_;
    bool reading_ = false;
    std::size_t part_ = 0;
    int page_ = 0;
    std::array<int, partCount> lists_{};
    skateboard::ReaderScreen reader_;
    mutable std::array<skateboard::ListRow, maxRows> rows_{};
    mutable skateboard::ListModel list_{};
};
