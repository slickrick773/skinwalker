#include <Arduino.h>
#include "wifi_fixture.h"
#include "batch_cases.h"
static WifiFixture radio;
static int active=-1;
static char command[24];
static unsigned used;
void setup(){Serial.begin(115200);Serial.setTxTimeoutMs(0);}
void loop(){
  while(Serial.available()){
    char c=Serial.read();
    if(c=='\n'){
      command[used]=0;
      if(!strcmp(command,"STOP")){
        bool stopped=radio.stop();
        if(stopped)active=-1;
        Serial.printf("OFF,%d\n",stopped);
      }else if(!strcmp(command,"STATUS")){
        Serial.printf("STATE,%d,%d,%d\n",active,radio.on(),radio.error());
      }else{
        unsigned i;char extra;
        if(sscanf(command,"SHIELDED %u%c",&i,&extra)==1 && i<sizeof(cases)/sizeof(*cases) && !radio.on()){
          const auto &f=cases[i];
          Profile p{i,f.label,f.name,0,0,0,f.address};
          bool ok=radio.start(p,18);
          active=ok?int(i):-1;
          Serial.printf("ON,%u,%d\n",i,ok);
        }
      }
      used=0;
    }else if(used<sizeof(command)-1)command[used++]=c;
  }
  delay(5);
}
