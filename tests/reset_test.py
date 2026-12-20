"""Tap DEFAULTS on the real page with the settings loop facing a store that never reads."""
import app_host

loop = (app_host.root / "src/main.cpp").read_text().split("void loop() {", 1)[1]
save = loop[loop.index("    const auto& settings = app.displaySettings();"):loop.index("    const bool running = schedule.running")]
app_host.run(r"""
#include "settings_store.h"
struct Store {
    unsigned writes=0,reads=0;
    DisplaySettings saved{};
    bool begin(const char*){return true;}
    size_t putBytes(const char*,const void* data,size_t size){
        ++writes;assert(size==sizeof saved);memcpy(&saved,data,size);return size;
    }
};
struct UiStore {
    Store& s;
    settings_store::Look look(const char*){++s.reads;return settings_store::Look::Error;}
    size_t length(const char*){return 0;}
    size_t get(const char*,void*,size_t){return 0;}
    uint8_t byte(const char*,uint8_t d){return d;}
};
int main(){
    Size size{320,480};
    App app{0};app.tick(now);
    Store preferences;
    settings_store::Keeper settingsKeeper;
    settingsKeeper.atStart=app.displaySettings();
    bool settingsUnsaved=false,preferencesReady=true;
    uint32_t settingsReadAt=0,settingsTriedAt=0,settingsRetryMs=10000;
    struct Panel{int rotation(){return 0;}void rotate(int){} Size screen(){return {};}}board,display;
    struct RuntimeStub{void resize(Size){}} stub,*runtime=&stub;
    struct {void println(const char*){} void printf(const char*,int,unsigned,int){}} Serial;
    auto step=[&]{
""" + save + r"""
    };
    auto tap=[&](Point point){
        for(auto phase:{PointerPhase::Down,PointerPhase::Up})
            if(auto a=app.dispatch({phase,point,app.generation()},true))app.perform(a);
        app.tick(now);step();
    };
    auto word=[&](const char* label){
        struct Find:Painter{
            const char* label;Point at{};
            void fill(Rect,uint16_t)override{}
            void text(Rect r,const char* s,uint16_t,int)override{
                if(!strcmp(s,label))at={r.x+r.w/2,r.y+r.h/2};
            }
        } find;
        find.label=label;app.paint(find,size,app.theme());
        assert(find.at.y>0);tap(find.at);
    };
    Strict page;app.paint(page,size,app.theme());
    tap({15,15});tap({40,115}); // Ordinary edit while the read is failing.
    assert(settingsUnsaved && app.saveFault);
    for(int i=0;i<512;++i){now+=settingsRetryMs;step();}
    assert(preferences.reads>=512 && !settingsKeeper.known && !preferences.writes);
    tap({size.width*5/6,60});word("RESET");
    assert(app.saveFault && !settingsKeeper.known && !preferences.writes);
    word("SURE?");
    assert(settingsKeeper.known && !app.saveFault && preferences.writes==1);
    assert(!memcmp(&preferences.saved,&app.displaySettings(),sizeof(DisplaySettings)));
    now+=settingsRetryMs;step();assert(preferences.writes==1);
}
""")
