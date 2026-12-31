"""Check both startup paths, including storage before the first count reservation."""
from pathlib import Path
import re, subprocess, tempfile, unittest

root=Path(__file__).resolve().parents[1]
class Startup(unittest.TestCase):
    def test_evidence(self):
        readme=(root/"docs/USING.md").read_text()
        self.assertTrue("SAVE FAULT" in readme and "reserve" in readme and "withdraw" in readme)
        self.assertTrue("pads" in (root/"DISCLAIMER.md").read_text())
        release=(root/"docs/releases/v0.1.0.md").read_text()
        self.assertTrue("before key support" in release and "idle" in release)
    def test_version(self):
        # What the board shows is the release the README offers, and that release has notes.
        version=(root/"src/version.h").read_text().split('"')[1]
        readme=(root/"README.md").read_text()
        self.assertTrue("[Get v%s]"%version in readme and "docs/releases/v%s.md"%version in readme)
        self.assertEqual(set(re.findall(r"skinwalker-([0-9.]+)-(?:installer|papers|handheld|node)",readme)),{version})
        self.assertTrue((root/("docs/releases/v%s.md"%version)).read_text().startswith("# Skinwalker v%s\n"%version))
    def test_hand_host(self):
        self.assertTrue("beginBleHost(" in (root/"src/main.cpp").read_text())
    def test_node_host(self):
        self.assertTrue("beginBleHost(" in (root/"bench/wifi/src/node_role.h").read_text())
    def test_hand_counter(self):
        self.assertTrue("readCount(" in (root/"src/node_controller.h").read_text())
    def test_node_counter(self):
        self.assertTrue("readCount(" in (root/"bench/wifi/src/main.cpp").read_text())

    def test_count_read(self):
        prefs=(root/"nodes/kept_prefs.h").read_text()
        start=prefs.index("    Look open(")
        count=prefs.index("    bool readCount(")
        code="""
#include <cassert>
#include "seal.h"
namespace nodekit {
enum class Look{Absent,Present,Error};
using esp_err_t=int;
using nvs_handle_t=int;
enum {ESP_OK,ESP_ERR_NVS_NOT_FOUND,NVS_READONLY};
int opening,reading;
int nvs_open(const char*,int,int*){return opening;}
void nvs_close(int){}
int nvs_get_u32(int,const char*,uint32_t* out){*out=73;return reading;}
struct Store {const char* space="";
""" + prefs[start:prefs.index("    Look look(")] + prefs[count:prefs.index("    size_t length(")] + """
};}
int main(){
    using namespace nodekit;
    Store store;Counter c;c.begin(10);
    opening=-1;assert(!store.readCount(c) && c.limit==10);
    opening=ESP_OK;reading=-1;assert(!store.readCount(c) && c.limit==10);
    reading=ESP_OK;assert(store.readCount(c) && c.limit==73 && c.next==73);
    reading=ESP_ERR_NVS_NOT_FOUND;assert(store.readCount(c) && c.limit==0);
    c.begin(10);opening=ESP_ERR_NVS_NOT_FOUND;assert(store.readCount(c) && c.limit==0);
}"""
        with tempfile.TemporaryDirectory() as tmp:
            exe=str(Path(tmp)/"read-count")
            subprocess.run(["c++","-std=c++17","-I"+str(root/"nodes"),"-I"+str(root/"tests/shim"),"-x","c++","-","-o",exe],input=code,text=True,check=True)
            subprocess.run([exe],check=True)

    def test_renew_keeps_a_good_link(self):
        # A count that failed once at the start marks a fault. The owner's reset must not throw away a
        # pairing that reads well by then; only a record that still cannot be read is replaced.
        hand=(root/"src/node_controller.h").read_text()
        make=hand[hand.index("    static uint16_t make("):hand.index("public:")]
        both=hand[hand.index("    void load(){"):hand.index("    bool enabled() const")]
        code="""
#include <cassert>
#include <cstdint>
#include <cstring>
struct Preferences{bool begin(const char*,bool){return true;}void end(){}};
unsigned esp_random(){return 0x5151;}
void esp_fill_random(uint8_t* out,unsigned n){memset(out,7,n);}
bool countBroken,linkBroken;unsigned forgets,reads;uint16_t keptNet;uint8_t keptKey[16];
namespace nodekit {
constexpr unsigned keyBytes=16;
enum class KeptState{None,Good,Fault};
struct Counter{bool begun=false;void begin(uint32_t){begun=true;}};
struct PrefStore{Preferences& p;const char* space;bool readCount(Counter& c){if(countBroken)return false;c.begin(0);return true;}};
bool blank(const uint8_t* k,unsigned n){for(unsigned i=0;i<n;++i)if(k[i])return false;return true;}
KeptState readKept(PrefStore&,uint16_t& n,uint8_t key[keyBytes]){
    ++reads;n=0;memset(key,0,keyBytes);
    if(linkBroken)return KeptState::Fault;
    if(!keptNet)return KeptState::None;
    n=keptNet;memcpy(key,keptKey,keyBytes);return KeptState::Good;
}
bool forgetKept(PrefStore&){++forgets;keptNet=0;linkBroken=false;return true;}
bool writeKept(PrefStore&,uint16_t n,const uint8_t* key){keptNet=n;memcpy(keptKey,key,keyBytes);return true;}
}
struct Controller{
    nodekit::Counter counter;
    struct {uint16_t network=0;uint8_t key[nodekit::keyBytes]{};} group;
    bool keptFault=false;
""" + make + both + """
};
int main(){
    keptNet=0x4F2A;memset(keptKey,9,sizeof keptKey);
    {   // The count fails once at the start; by the reset it reads. The pairing is kept.
        Controller c;countBroken=true;c.load();assert(c.keptFault && !c.group.network);
        countBroken=false;reads=forgets=0;
        assert(c.renew() && !c.keptFault && reads==1 && !forgets);
        assert(c.group.network==0x4F2A && keptNet==0x4F2A && c.group.key[0]==9);
        assert(!c.renew());
    }
    {   // A record that still cannot be read is replaced, as before.
        Controller c;linkBroken=true;c.load();assert(c.keptFault);
        forgets=0;assert(c.renew() && forgets==1 && c.group.network==0x5151 && keptNet==0x5151);
    }
    {   // While the count still cannot be read, nothing is touched.
        Controller c;countBroken=true;keptNet=0x4F2A;c.load();forgets=0;
        assert(!c.renew() && c.keptFault && !forgets && keptNet==0x4F2A);
    }
}"""
        with tempfile.TemporaryDirectory() as tmp:
            exe=str(Path(tmp)/"renew")
            subprocess.run(["c++","-std=c++17","-x","c++","-","-o",exe],input=code,text=True,check=True)
            subprocess.run([exe],check=True)

if __name__=="__main__":unittest.main()
