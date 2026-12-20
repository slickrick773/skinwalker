// The kept display settings, and the one-time move from what an earlier build kept (src/settings_store.h).
#include <cstddef>
#include <cstdint>
#include "skinwalker_themes.h"
#include "schedule.h"
#include "display_settings.h"
#include "settings_store.h"
#include <cassert>
#include <cstring>
#include <map>
#include <string>
#include <vector>
struct Store {
    std::map<std::string,std::vector<uint8_t>> kept;bool shortRead=false,deaf=false,markerFails=false;
    bool has(const char* n){return kept.count(n)!=0;}
    settings_store::Look look(const char* n){return deaf?settings_store::Look::Error:has(n)?settings_store::Look::Present:settings_store::Look::Absent;}
    std::size_t length(const char* n){return has(n)?kept[n].size():0;}
    std::size_t get(const char* n,void* out,std::size_t bytes){if(!has(n) || shortRead || kept[n].size()<bytes)return 0;std::memcpy(out,kept[n].data(),bytes);return bytes;}
    uint8_t byte(const char* n,uint8_t otherwise){return !markerFails && has(n)?kept[n][0]:otherwise;}
    void put(const char* n,const DisplaySettings& v,std::size_t bytes=sizeof(DisplaySettings)){const auto* p=reinterpret_cast<const uint8_t*>(&v);kept[n].assign(p,p+bytes);}
};
using settings_store::Read;
int main(){
    DisplaySettings out,fresh;
    Store none;assert(settings_store::read(none,out)==Read::Nothing);
    // What this build keeps comes back as kept.
    DisplaySettings mine;mine.brightness=40;mine.volume=20;mine.theme=2;
    Store now;now.put(settings_store::name,mine);
    assert(settings_store::read(now,out)==Read::Loaded && out.brightness==40 && out.volume==20 && out.theme==2);
    // An earlier build's record in the old order of themes: moved, and said to be, so that it is kept under
    // the new name. Read again before that write lands (power went), it moves the same, not twice.
    DisplaySettings old;old.theme=1;old.brightness=60;
    Store before;before.put(settings_store::oldName,old);
    DisplaySettings first,second;
    assert(settings_store::read(before,first)==Read::Moved && first.theme==themeFromKitList(1) && first.brightness==60);
    assert(settings_store::read(before,second)==Read::Moved && second.theme==first.theme);
    assert(before.kept.size()==1);                                           // Nothing was written by reading.
    // The same record from a build that had already moved it (its note says so): taken as it is.
    Store marked=before;marked.kept["theme-list"]={2};
    marked.markerFails=true;assert(settings_store::read(marked,out)==Read::Unreadable);
    marked.markerFails=false;assert(settings_store::read(marked,out)==Read::Moved && out.theme==1);
    // Once the new record is there, the old one and its note are never read again.
    marked.put(settings_store::name,mine);
    assert(settings_store::read(marked,out)==Read::Loaded && out.theme==2);
    // A record from before a field was added: the field is as a new board has it.
    Store shorter;shorter.put(settings_store::oldName,old,offsetof(DisplaySettings,volume));shorter.kept["theme-list"]={2};
    assert(settings_store::read(shorter,out)==Read::Moved && out.volume==fresh.volume && out.brightness==60);
    // A read that fails, a length no build wrote, a value no row can show: unreadable, and nothing is loaded.
    DisplaySettings kept=mine;kept.brightness=70;out=kept;
    Store failing=now;failing.shortRead=true;assert(settings_store::read(failing,out)==Read::Unreadable && out.brightness==70);
    Store odd;odd.put(settings_store::name,mine,3);assert(settings_store::read(odd,out)==Read::Damaged);
    DisplaySettings wild=mine;wild.textSize=9;Store bad;bad.put(settings_store::name,wild);assert(settings_store::read(bad,out)==Read::Damaged && out.brightness==70);
    // A storage that cannot say whether the record is there has not said "nothing kept".
    Store deaf=now;deaf.deaf=true;assert(settings_store::read(deaf,out)==Read::Unreadable && out.brightness==70);
    Store deafEmpty;deafEmpty.deaf=true;assert(settings_store::read(deafEmpty,out)==Read::Unreadable);
    // A failed read of the old record never counts as "moved": the next start reads it again.
    Store oldFailing=before;oldFailing.shortRead=true;assert(settings_store::read(oldFailing,out)==Read::Unreadable);

    using settings_store::Keeper;using settings_store::Step;
    {   // The fault: the read fails at the start, the screen shows a new board's settings, a row is changed, and
        // the save wrote those over everything kept. Now the save is held, the read is made again, and what was
        // kept comes back with only the changed row as the screen has it.
        Store s=now;s.shortRead=true;                                        // Kept: brightness 40, volume 20, theme 2.
        Keeper k;DisplaySettings shown;k.atStart=shown;
        assert(settings_store::read(s,shown)==Read::Unreadable && !k.known);
        shown.textSize=2;                                                    // Changed on the screen meanwhile.
        DisplaySettings merged;
        assert(settings_store::retry(&s,k,shown,merged)==Step::Hold && !k.known && k.tries==1);
        s.shortRead=false;
        assert(settings_store::retry(&s,k,shown,merged)==Step::Apply && k.known);
        assert(merged.brightness==40 && merged.volume==20 && merged.theme==2 && merged.textSize==2 && merged.valid());
    }
    {   // A row put back to what a new board has is not a change, so the kept value stands; nothing changed, all kept.
        Store s=now;Keeper k;DisplaySettings shown;k.atStart=shown;DisplaySettings merged;
        assert(settings_store::retry(&s,k,shown,merged)==Step::Apply && merged.brightness==40 && merged.volume==20 && merged.theme==2 && merged.textSize==mine.textSize);
    }
    {   // An earlier build's record read late is still moved once, and merged the same way.
        Store s=before;Keeper k;DisplaySettings shown;k.atStart=shown;shown.volume=5;DisplaySettings merged;
        assert(settings_store::retry(&s,k,shown,merged)==Step::Apply && merged.theme==themeFromKitList(1) && merged.brightness==60 && merged.volume==5);
    }
    {   // Nothing kept after all, or a thing that is no record: nothing to lose, saving goes on.
        Store empty;Keeper k;DisplaySettings shown,merged;
        assert(settings_store::retry(&empty,k,shown,merged)==Step::Clear && k.known);
        Keeper k2;assert(settings_store::retry(&odd,k2,shown,merged)==Step::Clear && k2.known);
    }
    {   // Even a long outage cannot authorize a replacement.
        Keeper k;DisplaySettings shown,merged;
        for(int i=0;i<20;++i)assert(settings_store::retry(static_cast<Store*>(nullptr),k,shown,merged)==Step::Hold && !k.known && !k.tries);
        Store s=now;s.shortRead=true;
        for(int i=0;i<300;++i)assert(settings_store::retry(&s,k,shown,merged)==Step::Hold && !k.known);
        shown.volume=5;s.shortRead=false;
        assert(settings_store::retry(&s,k,shown,merged)==Step::Apply && k.known && merged.volume==5 && merged.brightness==40);
    }
    return 0;
}
