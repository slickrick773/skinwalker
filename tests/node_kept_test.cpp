// The kept network and key, against a store that can be made to fail (nodes/kept.h).
#include "../nodes/kept.h"
#include <cassert>
#include <map>
#include <set>
#include <string>
#include <vector>
using namespace nodekit;
struct Store {
    std::map<std::string,std::vector<uint8_t>> kept;
    bool refusePut=false,shortRead=false;unsigned puts=0,removes=0;
    std::set<std::string> cannotAsk;      // Names the store cannot say anything about.
    bool has(const char* n){return kept.count(n)!=0;}
    Look look(const char* n){return cannotAsk.count(n)?Look::Error:has(n)?Look::Present:Look::Absent;}
    size_t length(const char* n){return has(n)?kept[n].size():0;}
    size_t get(const char* n,void* out,size_t bytes){if(!has(n) || shortRead || kept[n].size()<bytes)return 0;std::memcpy(out,kept[n].data(),bytes);return bytes;}
    size_t put(const char* n,const void* in,size_t bytes){if(refusePut)return 0;++puts;kept[n].assign(static_cast<const uint8_t*>(in),static_cast<const uint8_t*>(in)+bytes);return bytes;}
    Look word(const char* n,uint16_t& out){
        out=0;if(cannotAsk.count(n))return Look::Error;
        if(!has(n))return Look::Absent;
        if(kept[n].size()==2)out=uint16_t(kept[n][0]|kept[n][1]<<8);
        return Look::Present;
    }
    bool remove(const char* n){if(cannotAsk.count(n))return false;++removes;kept.erase(n);return true;}
    void old(const uint8_t* key,uint16_t net){kept["key"].assign(key,key+keyBytes);if(net)kept["net"]={uint8_t(net),uint8_t(net>>8)};}
};
static const uint8_t key[keyBytes]={9,8,7,6,5,4,3,2,1,1,2,3,4,5,6,7};

int main(){
    uint16_t n=7;uint8_t k[keyBytes];
    // Nothing kept is nothing kept, and only that.
    Store fresh;assert(readKept(fresh,n,k)==KeptState::None && !n && blank(k,keyBytes));
    // One write keeps both, and both come back.
    assert(writeKept(fresh,0x4F2A,key) && fresh.puts==1 && fresh.kept.size()==1);
    assert(readKept(fresh,n,k)==KeptState::Good && n==0x4F2A && !std::memcmp(k,key,keyBytes));
    assert(!writeKept(fresh,0,key));
    uint8_t none[keyBytes]{};assert(!writeKept(fresh,0x4F2A,none));

    // The record is there and the read fails. That is a fault, never "nothing kept":
    // nothing is handed back to make a network on, and nothing is written over it.
    fresh.shortRead=true;const unsigned before=fresh.puts;
    assert(readKept(fresh,n,k)==KeptState::Fault && !n && blank(k,keyBytes) && fresh.puts==before);
    fresh.shortRead=false;assert(readKept(fresh,n,k)==KeptState::Good && n==0x4F2A);       // It was not harmed.
    // A record of another length, another version, no number or no key: each a fault.
    Store cut=fresh;cut.kept["link"].pop_back();assert(readKept(cut,n,k)==KeptState::Fault);
    Store later=fresh;later.kept["link"][0]=2;assert(readKept(later,n,k)==KeptState::Fault);
    Store unnumbered=fresh;unnumbered.kept["link"][1]=unnumbered.kept["link"][2]=0;assert(readKept(unnumbered,n,k)==KeptState::Fault);
    Store keyless=fresh;std::fill(keyless.kept["link"].begin()+3,keyless.kept["link"].end(),0);assert(readKept(keyless,n,k)==KeptState::Fault);

    // What an earlier build kept, in two parts: read, and written as the one record. The parts stay.
    Store two;two.old(key,0x1234);
    assert(readKept(two,n,k)==KeptState::Good && n==0x1234 && !std::memcmp(k,key,keyBytes) && two.has("link") && two.has("key"));
    two.kept.erase("key");two.kept.erase("net");assert(readKept(two,n,k)==KeptState::Good && n==0x1234);
    // Not taken, the one write is tried again at the next start and the old parts still serve.
    Store slow;slow.old(key,0x1234);slow.refusePut=true;
    assert(readKept(slow,n,k)==KeptState::Good && n==0x1234 && !slow.has("link"));
    // An old key that cannot be read is a fault too; an old key with no number is an adding cut short.
    Store unread;unread.old(key,0x1234);unread.shortRead=true;assert(readKept(unread,n,k)==KeptState::Fault && !n);
    Store half;half.old(key,0);assert(readKept(half,n,k)==KeptState::None && !n && blank(k,keyBytes));

    // The record is whole and the store cannot say whether it is there. A fault,
    // never "nothing kept": no number, no key, nothing written, and the record as it was once the store answers.
    {
        Store deaf;assert(writeKept(deaf,0x4F2A,key));
        const unsigned wrote=deaf.puts;
        deaf.cannotAsk={"link"};
        assert(readKept(deaf,n,k)==KeptState::Fault && !n && blank(k,keyBytes) && deaf.puts==wrote);
        assert(!forgetKept(deaf) && deaf.has("link"));                // Nor is it forgotten unseen.
        deaf.cannotAsk.clear();
        assert(readKept(deaf,n,k)==KeptState::Good && n==0x4F2A && !std::memcmp(k,key,keyBytes));
    }
    // The same of what an earlier build kept: the old key cannot be asked after, or it is there and its
    // number cannot be. Each a fault, and nothing is made in its place.
    {
        Store deaf;deaf.old(key,0x1234);deaf.cannotAsk={"key"};
        assert(readKept(deaf,n,k)==KeptState::Fault && !n && blank(k,keyBytes) && !deaf.puts);
        deaf.cannotAsk={"net"};
        assert(readKept(deaf,n,k)==KeptState::Fault && !n && blank(k,keyBytes) && !deaf.puts);
        deaf.cannotAsk.clear();
        assert(readKept(deaf,n,k)==KeptState::Good && n==0x1234);
    }
    // Forgetting leaves nothing a later start would read, the old parts included.
    Store gone;gone.old(key,0x1234);assert(readKept(gone,n,k)==KeptState::Good && forgetKept(gone) && gone.kept.empty());
    assert(readKept(gone,n,k)==KeptState::None);
    return 0;
}
