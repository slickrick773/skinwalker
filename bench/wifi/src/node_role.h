#pragma once
#include "../../../nodes/link.h"
#include "../../../nodes/seal.h"

namespace {
using namespace nodekit;
Radio nodeRadio;
uint8_t nodeId[3];
uint16_t network;                 // The handheld this node belongs to; 0 until one adds it.
uint8_t key[keyBytes];            // Its key, handed over with the network at ADD.
uint16_t challenge, lastRun;
uint32_t heardAt, heldSince, publishedAt;
uint32_t heardCount;              // The handheld's highest count taken; an older frame is refused.
Counter counter;                  // This node's own count, kept rising across restarts.
bool bleReady, heard, held;
bool keptFault;                   // The kept network is there and could not be read: this node takes nobody until told to forget.
Message published{};              // What was last said, before its count and tag.
bool hasPublished;
bool forgotThisHold;              // The button has done its work for this press.
// The challenge a run was started with is spent when that run is over, however it ended and whether or
// not this node could say so meanwhile: a report taken off the air mid-run used to leave it standing.
bool spent;
uint16_t spentChallenge;
// A new challenge that is never the one it replaces: the random source may give the same number twice.
uint16_t another(uint16_t old){uint16_t n;do n=uint16_t(nonce());while(n==old);return n;}
// What this node last said is no longer so and it cannot say what is: its report has been taken off the air,
// or is still being taken off. No run is started while that lasts.
bool unsaid;
uint8_t unsaidTold;               // 0 nothing told, 1 told "off the air", 2 told "will not come off".

// What cannot be said anew must not go on being said as it was: the report on the air may say IDLE while a
// run is live. It is taken off, and nodeTick() comes back here every tick
// until something true is on the air again.
void withdraw(){
    hasPublished=false;unsaid=true;
    const uint8_t now=nodeRadio.quiet()?1:2;
    if(unsaidTold!=now){unsaidTold=now;Serial.printf("NODE,report=withdrawn,off_air=%u\n",unsigned(now==1));}
}

void nodeUsb() {
    static char line[48];
    static unsigned used;
    static bool overflow;
    for(unsigned budget=0;budget<sizeof line && Serial.available();++budget){
        const int c=Serial.read();
        if(c=='\n'){
            line[used]=0;
            if(!overflow && !strcmp(line,"NODE-ID"))
                Serial.printf("NODE-ID,TX%u,network=%u\n",unsigned(windowChannel),unsigned(network!=0));
            used=0;overflow=false;
        } else if(used<sizeof line-1)line[used++]=char(c);
        else overflow=true;
    }
}
void nodeSetup(){
    challenge=nonce();
    nodeIdentity(nodeId);
    if(!loadCount(counter)){
        keptFault=true;bleReady=false;network=0;
        Serial.println("NODE,count=fault");
        return;
    }
    keptFault=loadLink(network,key)==nodekit::KeptState::Fault;
    if(keptFault)Serial.println("NODE,kept=fault,hold_button=forget");
    bleReady=skateboard::platform::esp32c5::beginBleHost();
}
void forget(){keptFault=false;network=0;memset(key,0,sizeof key);heardCount=0;windowChannel=0;heard=false;}
void nodeTick(){
    nodeUsb();
    // The button held for three seconds while nothing runs: forget the handheld and its key. It is read in
    // every state, also when the count could not be read or Bluetooth did not start, which is when it is
    // needed most (it was read only after both had gone well). In those two states it
    // also asks again for the count and for Bluetooth, so the node can come back without a power cycle.
    if(!forgetHeld() || live){held=false;forgotThisHold=false;}
    else if(!held){held=true;heldSince=millis();}
    else if(!forgotThisHold && (network || keptFault || !bleReady) && millis()-heldSince>=3000 && saveLink(0,nullptr)){
        forget();forgotThisHold=true;
        if(!bleReady){
            if(loadCount(counter))bleReady=skateboard::platform::esp32c5::beginBleHost();
            Serial.printf("NODE,forgot=1,ready=%u\n",unsigned(bleReady));
        }
    }
    if(!bleReady)return;
    if(spent && !live){if(challenge==spentChallenge)challenge=another(challenge);spent=false;}
    if(!nodeRadio.listen()){withdraw();return;}
    Message command;uint32_t at;
    if(nodeRadio.command(command,at) && millis()-at<staleMs){
        if(command.kind==Kind::Add){
            // A node with no network takes the first Add that names it, which a handheld sends
            // only while its owner has adding open. After that it takes no other.
            const auto h=handover(command);
            // A node whose kept record could not be read is not one with no network: it takes nobody.
            if(!network && !keptFault && !held && !memcmp(h.id,nodeId,3) && saveLink(h.network,h.key)){
                network=h.network;memcpy(key,h.key,sizeof key);heardCount=0;
            }
        } else if(network && command.network==network && command.count>heardCount && sealed(command,key)){
            heardCount=command.count;
            const unsigned mine=command.channelOf(nodeId);
            // A channel is taken first and acted on after: a Start is refused by a node that
            // did not already hold the channel it names, and so has not reported from it.
            const bool had=mine && mine==windowChannel;
            if(mine){heard=true;heardAt=at;}
            if(!live && mine)windowChannel=uint8_t(mine);
            if(had && command.challenge(mine)==challenge){
                if(command.kind==Kind::Stop && (!live || lastRun==command.run)){
                    lastRun=command.run;
                    if(stopRadio())challenge=another(challenge);
                } else if(command.kind==Kind::Start && !live && !fault && !unsaid && lastRun!=command.run){
                    lastRun=command.run;
                    if(!beginRole('l')){fault=true;stopRadio();}
                    else{spent=true;spentChallenge=challenge;}
                }
            }
        }
    }
    // A node keeps its channel only while its handheld is heard; a run is seen out first.
    if(!live && windowChannel && (!heard || millis()-heardAt>=staleMs)){windowChannel=0;heard=false;}
    Message status;
    status.channel=windowChannel;status.run=lastRun;status.network=network;
    status.state=fault||!ready?State::Fault:live?State::Running:State::Idle;
    // Retire the start challenge at every autonomous expiry as well as STOP.
    if(hasPublished && published.state==State::Running && status.state!=State::Running &&
       challenge==published.challengeA)challenge=another(challenge);
    memcpy(status.idA,nodeId,3);status.challengeA=challenge;
    // Said again, with a new count, at least every resendMs, so the handheld hears it as fresh.
    if(!hasPublished || memcmp(&published,&status,sizeof status) || !nodeRadio.transmitting() ||
       millis()-publishedAt>=resendMs){
        Message out=status;
        if(network && !seal(out,key,counter.take(saveCount))){withdraw();return;}
        hasPublished=nodeRadio.send(out);
        if(hasPublished){published=status;publishedAt=millis();unsaid=false;unsaidTold=0;}
        else withdraw();
    }
}
}
