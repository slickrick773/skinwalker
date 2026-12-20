// What a handheld or a node keeps across power: the network it is on and that network's key.
//
// They are one record under one name, written in one go, so neither is ever kept without the other. A
// record that is there and cannot be read is a FAULT and is never taken for "nothing kept": a handheld
// that made a new key then would strand every node it had added, and a node that called itself unowned
// would take the next handheld to ask. A fault stays until the owner clears it (the handheld's DEFAULTS
// RESET, a node's button held).
//
// Whether a name is in the store has three answers, not two: it is there, it is not, or the store could not
// say. "Could not say" is a fault as well. Taken for "not there" it let a handheld whose record was whole
// make a new key over it.
//
// Builds before this kept the two apart, as "key" and "net". Those are read once and written as the one
// record; they are left where they are.
#pragma once
#include "seal.h"
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace nodekit {
enum class KeptState : uint8_t {None,Good,Fault};
enum class Look : uint8_t {Absent,Present,Error};
struct KeptRecord {uint8_t version;uint8_t network[2];uint8_t key[keyBytes];};
inline constexpr uint8_t keptVersion=1;
inline constexpr char keptName[]="link";

// Store: look(name) and word(name,out) give a Look; length(name), get(name,out,bytes), put(name,in,bytes),
// remove(name), which is true only when the name is known to be gone.
template <class Store> bool writeKept(Store& s,uint16_t network,const uint8_t* key) {
    if(!network || blank(key,keyBytes))return false;
    KeptRecord r{keptVersion,{uint8_t(network),uint8_t(network>>8)},{}};
    std::memcpy(r.key,key,keyBytes);
    return s.put(keptName,&r,sizeof r)==sizeof r;
}
template <class Store> KeptState readKept(Store& s,uint16_t& network,uint8_t key[keyBytes]) {
    network=0;std::memset(key,0,keyBytes);
    const Look one=s.look(keptName);
    if(one==Look::Error)return KeptState::Fault;
    if(one==Look::Present) {
        KeptRecord r{};
        if(s.length(keptName)!=sizeof r || s.get(keptName,&r,sizeof r)!=sizeof r || r.version!=keptVersion)return KeptState::Fault;
        const uint16_t n=uint16_t(r.network[0]|r.network[1]<<8);
        if(!n || blank(r.key,keyBytes))return KeptState::Fault;
        network=n;std::memcpy(key,r.key,keyBytes);
        return KeptState::Good;
    }
    const Look before=s.look("key");
    if(before==Look::Error)return KeptState::Fault;
    if(before==Look::Absent)return KeptState::None;
    uint8_t old[keyBytes]{};
    if(s.length("key")!=keyBytes || s.get("key",old,keyBytes)!=keyBytes || blank(old,keyBytes))return KeptState::Fault;
    // A key with no number is an adding that was cut short before anything could use it: nothing is kept.
    uint16_t n=0;
    const Look number=s.word("net",n);
    if(number==Look::Error)return KeptState::Fault;      // The key is there and its number cannot be asked for.
    if(number==Look::Absent || !n)return KeptState::None;
    network=n;std::memcpy(key,old,keyBytes);
    writeKept(s,n,old);                   // Not taken this time, it is tried again at the next start.
    return KeptState::Good;
}
// Forgets, the one record first. True when nothing is left that a later start would read.
template <class Store> bool forgetKept(Store& s) {
    const bool gone=s.remove(keptName);
    const bool number=s.remove("net"),old=s.remove("key");
    return gone && number && old;
}
}
