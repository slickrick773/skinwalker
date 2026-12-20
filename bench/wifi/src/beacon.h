#pragma once
#include <cstdint>
#include <cstddef>
#include <cstdio>
#include <cstring>
inline size_t loadBeacon(unsigned id,uint8_t* out,size_t capacity){
 if(id>=40||!out||capacity<96)return 0;
 memset(out,0,96);out[0]=0x80;memset(out+4,255,6);
 uint8_t address[6]={0x02,0,0,0x40,0,static_cast<uint8_t>(id)};
 memcpy(out+10,address,6);memcpy(out+16,address,6);out[32]=100;out[34]=1;
 char name[24];const auto n=snprintf(name,sizeof name,"BENCH LOAD %02u",id);
 size_t at=36;out[at++]=0;out[at++]=static_cast<uint8_t>(n);memcpy(out+at,name,n);at+=n;
 const uint8_t tail[]={1,4,0x82,0x84,0x8b,0x96,3,1,6};memcpy(out+at,tail,sizeof tail);return at+sizeof tail;
}
