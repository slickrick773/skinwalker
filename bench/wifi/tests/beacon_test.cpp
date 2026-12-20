#include "../src/beacon.h"
#include <cassert>
#include <set>
#include <string>
int main(){std::set<std::string> addresses;for(unsigned i=0;i<40;++i){uint8_t b[98];memset(b,0xaa,sizeof b);auto n=loadBeacon(i,b,96);assert(n>36&&n<=96&&b[0]==0x80);assert(b[96]==0xaa&&b[97]==0xaa);assert((b[10]&3)==2);assert(!memcmp(b+10,b+16,6));addresses.insert(std::string((char*)b+10,6));assert(b[n-3]==3&&b[n-2]==1&&b[n-1]==6);assert(b[36]==0&&b[37]==13);assert(!memcmp(b+38,"BENCH LOAD ",11));}assert(addresses.size()==40);uint8_t b[96];assert(!loadBeacon(40,b,96));assert(!loadBeacon(0,b,95));assert(!loadBeacon(0,nullptr,96));}
