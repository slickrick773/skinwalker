// Where the display settings are kept, and how what an earlier build kept is read.
//
// They are one record under one name, in the themes' present order, written in one go. Builds to 2026-12-19
// kept the record as "display" with a note beside it ("theme-list") of which order its theme was in, and
// moved the theme by writing the record and then the note: two writes, and power lost between them moved it
// twice. That record is now only read. It is moved in memory and kept under the new name by the one write
// every change makes; the old record and its note are not touched, so a move cut short is made again the same.
// Part of main.cpp's single translation unit, after display_settings.h.
#pragma once
#include <cstddef>
#include <cstdint>

namespace settings_store {
inline constexpr char name[]="display-2";
inline constexpr char oldName[]="display";
// Unreadable: the storage could not answer, which is not "nothing kept". Damaged: something is kept under the
// name and it is no record of any build's (its length, or a value no row can show).
enum class Read : uint8_t {Nothing,Loaded,Moved,Unreadable,Damaged};
// Whether a name is kept: the storage can fail to say, and that is not "no".
enum class Look : uint8_t {Absent,Present,Error};
// The record grew by whole fields; each length it ever had is a record, anything else is not.
constexpr bool recordLength(std::size_t n) {
    return n==offsetof(DisplaySettings,volume) || n==offsetof(DisplaySettings,vendorRadio) || n==offsetof(DisplaySettings,toys) ||
           n==offsetof(DisplaySettings,crew) || n==offsetof(DisplaySettings,crewMore) || n==sizeof(DisplaySettings);
}
// Store: look(name), length(name), get(name,out,bytes), byte(name,otherwise).
// `out` is changed only when a whole record with values every row can show was read.
template <class Store> Read read(Store& s,DisplaySettings& out) {
    const Look now=s.look(name);
    if(now==Look::Error)return Read::Unreadable;
    const bool present=now==Look::Present;
    if(!present) {
        const Look before=s.look(oldName);
        if(before==Look::Error)return Read::Unreadable;
        if(before==Look::Absent)return Read::Nothing;
    }
    const char* from=present?name:oldName;
    const std::size_t n=s.length(from);
    if(!n)return Read::Unreadable;               // It is there and its length was not given: the storage, not the record.
    if(!recordLength(n))return Read::Damaged;
    DisplaySettings saved;                       // Fields a shorter record does not have stay as a new board has them.
    if(s.get(from,&saved,n)!=n)return Read::Unreadable;
    if(!present) {
        const Look note=s.look("theme-list");
        if(note==Look::Error)return Read::Unreadable;
        const auto version=note==Look::Absent?1:s.byte("theme-list",255);
        if(version==255)return Read::Unreadable;
        if(version<2)saved.theme=themeFromKitList(saved.theme);
    }
    if(!saved.valid())return Read::Damaged;
    out=saved;
    return present?Read::Loaded:Read::Moved;
}

// A start that could not read what is kept shows a new board's settings, and the first change made on the
// screen was then written over the kept ones: one failed read cost every saved setting. So a board in that state is not `known`: nothing is saved until the read has been made again.
// When it comes through, what was kept is put on, except the rows changed on the screen since the start.
// There is no timeout that makes unreadable settings safe to overwrite.
struct Keeper {
    bool known=false;uint8_t tries=0;
    // Only the owner confirming DEFAULTS may replace a record we still cannot read.
    void confirmReset(){known=true;}
    DisplaySettings atStart{};                   // What the screen showed when the read failed.
};
static_assert(sizeof(DisplaySettings)==offsetof(DisplaySettings,crewMore)+1,"the settings are single bytes, one after another: merge() goes by the byte");
// What was kept, with every row the screen has changed since the start as the screen has it.
inline DisplaySettings merge(const DisplaySettings& kept,const DisplaySettings& atStart,const DisplaySettings& shown) {
    DisplaySettings out=kept;
    const auto *was=reinterpret_cast<const uint8_t*>(&atStart),*is=reinterpret_cast<const uint8_t*>(&shown);
    auto* to=reinterpret_cast<uint8_t*>(&out);
    for(std::size_t i=0;i<sizeof out;++i)if(is[i]!=was[i])to[i]=is[i];
    return out;
}
enum class Step : uint8_t {Hold,Clear,Apply};
// One more try, for a board that is not `known`. `s` is null while the storage itself will not open: that is
// waited on without counting, since nothing can be saved over anything meanwhile. Hold: save nothing yet.
// Clear: there is nothing to lose, save as usual. Apply: put `out` on the screen and keep it.
template <class Store> Step retry(Store* s,Keeper& k,const DisplaySettings& shown,DisplaySettings& out) {
    if(!s)return Step::Hold;
    DisplaySettings kept;
    const Read r=read(*s,kept);
    if(r==Read::Loaded || r==Read::Moved){k.known=true;out=merge(kept,k.atStart,shown);return Step::Apply;}
    if(r==Read::Nothing || r==Read::Damaged){k.known=true;return Step::Clear;}
    if(k.tries<255)++k.tries;
    return Step::Hold;
}
}
