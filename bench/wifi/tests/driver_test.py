from pathlib import Path
import tempfile,subprocess,sys
root=Path(__file__).resolve().parents[1]
source=(Path(sys.argv[1]) if len(sys.argv)>1 else root/'src/main.cpp').read_text()
body=source[source.index('static bool ready='):]
prefix=r'''
#include <cstdint>
#include <cstring>
#include <cassert>
#include <cstdio>
#include "beacon.h"
using esp_err_t=int;using wifi_second_chan_t=int;
constexpr int ESP_OK=0,ESP_FAIL=-1,ESP_ERR_WIFI_NOT_STARTED=2,ESP_ERR_INVALID_STATE=3,ESP_ERR_NO_MEM=4,ESP_ERR_INVALID_ARG=258;
constexpr int WIFI_IF_AP=0,WIFI_SECOND_CHAN_NONE=0,WIFI_MODE_AP=1,WIFI_MODE_STA=2,WIFI_STORAGE_RAM=0,WIFI_AUTH_WPA2_PSK=2;
constexpr int WIFI_BAND_MODE_5G_ONLY=5,WIFI_BAND_MODE_2G_ONLY=2,WIFI_VND_IE_TYPE_BEACON=0,WIFI_VND_IE_ID_0=0;
struct wifi_init_config_t{int nvs_enable=0;};
#define WIFI_INIT_CONFIG_DEFAULT() wifi_init_config_t{}
struct wifi_config_t{struct {uint8_t ssid[32]{};uint8_t ssid_len=0;uint8_t password[64]{};int channel=0,authmode=0,max_connection=0,beacon_interval=0;}ap;};
enum Failure{None,Mac,Config,Start,Band,Channel,Marker,ClearMarker,Send,Stop,Pressure};
static Failure failure=None;static bool driverOn=false,vendor=false,wrongChannel=false,failPrimingStop=false;static int stopCalls=0,startCalls=0;static uint8_t actualChannel=6;static int bandMode=2,driverMode=1;
static unsigned logTimeout=100;static uint32_t nowMs=0,nowUs=0;static uint32_t millis(){return nowMs;}static uint32_t micros(){return nowUs;}static void delay(int){}
struct Logger{char command=0;void begin(int){}void setTxTimeoutMs(unsigned n){logTimeout=n;}int available(){return command!=0;}char read(){char c=command;command=0;return c;}template<class...T>void printf(const char*,T...){}void println(const char*){}};static Logger Serial;
static int esp_netif_init(){return 0;}static int esp_event_loop_create_default(){return 0;}static void* esp_netif_create_default_wifi_ap(){static int x;return &x;}
static int esp_wifi_init(wifi_init_config_t*){return 0;}static int esp_wifi_set_storage(int){return 0;}static int esp_wifi_set_mode(int mode){driverMode=mode;return 0;}static int esp_wifi_set_country_code(const char*,bool){return 0;}
static uint8_t configuredAddress[6]{};
static int esp_wifi_set_mac(int,uint8_t* address){
    if(failure==Mac)return ESP_FAIL;
    memcpy(configuredAddress,address,sizeof configuredAddress);
    return ESP_OK;
}
static char configuredName[33]{};
static int esp_wifi_set_config(int,wifi_config_t*c){memset(configuredName,0,sizeof configuredName);memcpy(configuredName,c->ap.ssid,c->ap.ssid_len);if(failure==Config||(bandMode==5&&c->ap.channel<15)||(bandMode==2&&c->ap.channel>14))return ESP_FAIL;actualChannel=c->ap.channel;return ESP_OK;}
static int esp_wifi_start(){++startCalls;if(failure==Start)return ESP_FAIL;assert(!vendor);driverOn=true;return ESP_OK;}
static int esp_wifi_stop(){++stopCalls;if(failure==Stop)return ESP_FAIL;driverOn=false;return ESP_OK;}
static int esp_wifi_set_band_mode(int b){if(!driverOn||failure==Band)return ESP_FAIL;bandMode=b;if(failPrimingStop)failure=Stop;return ESP_OK;}
static int esp_wifi_set_channel(uint8_t c,int){actualChannel=c;return failure==Channel?ESP_FAIL:ESP_OK;}
static int esp_wifi_get_channel(uint8_t*c,int*){*c=wrongChannel?1:actualChannel;return ESP_OK;}
static int esp_wifi_set_vendor_ie(bool on,int,int,const void*){if(failure==(on?Marker:ClearMarker))return ESP_FAIL;vendor=on;return ESP_OK;}
static int esp_wifi_80211_tx(int,const void*,int,bool){return failure==Send?ESP_FAIL:failure==Pressure?ESP_ERR_NO_MEM:ESP_OK;}
'''
tests=r'''
static void reset(){ready=false;live=false;fault=false;load=false;driverOn=false;vendor=false;wrongChannel=false;failPrimingStop=false;failure=None;bandMode=2;driverMode=1;requested=accepted=failed=indexAt=backpressure=0;lastError=0;nowMs=nowUs=began=told=lastTx=0;stopCalls=startCalls=0;Serial.command=0;logTimeout=100;setup();assert(ready&&!live&&!driverOn&&logTimeout==0);}
static void command(char c){Serial.command=c;loop();}
int main(){
reset();offeredWindows=0;channel=9;
for(unsigned epoch=0;epoch<20;++epoch){
 const unsigned start=6000*epoch+(1597*epoch+1381)%3500;
 const auto prior=offeredWindows;
 offerWindow(start-1);assert(offeredWindows==prior);
 failure=Pressure;offerWindow(start);assert(offeredWindows==prior);
 failure=None;offerWindow(start+1999);assert(offeredWindows==(prior|(1u<<epoch)));
 offerWindow(start+2000);assert(offeredWindows==(prior|(1u<<epoch)));
}
assert(offeredWindows==0xFFFFF);offerWindow(121381);assert(offeredWindows==0xFFFFF);
reset();command('2');assert(!strcmp(configuredName,"AB2-SYNTH")&&channel==1&&live&&!vendor&&!load);command('0');
reset();command('b');assert(!strcmp(configuredName,"AB2XSYNTH")&&channel==1&&live&&!vendor&&!load);command('0');
reset();command('3');assert(!strcmp(configuredName,"AB3-SYNTH")&&channel==1&&live&&!vendor&&!load);command('0');
reset();command('c');assert(!strcmp(configuredName,"AB3XSYNTH")&&channel==1&&live&&!vendor&&!load);command('0');
reset();command('4');assert(!strcmp(configuredName,"AB4-SYNTH")&&channel==1&&live&&!vendor&&!load);command('0');
reset();command('k');
assert(!strcmp(configuredName,"Cradlepoint SYNTH") && channel==6 && live && !vendor && !load);
assert((configuredAddress[0] & 3)==2);  // Locally administered unicast.
command('0');assert(!live && !driverOn);
reset();command('d');assert(!strcmp(configuredName,"AB4XSYNTH")&&channel==1&&live&&!vendor&&!load);command('0');
reset();command('f');assert(!strcmp(configuredName,"Flock-SYNTH")&&channel==1&&live&&!vendor&&!load);command('0');
command('g');assert(!strcmp(configuredName,"FlocX-SYNTH")&&channel==1&&live&&!vendor&&!load);command('0');
reset();command('a');assert(!strcmp(configuredName,"AXON-SYNTH")&&channel==1&&live&&!vendor&&!load);command('0');
command('x');assert(!strcmp(configuredName,"AXONXSYNTH")&&channel==1&&live&&!vendor&&!load);command('0');
reset();command('p');assert(!strcmp(configuredName,"Pineapple_SYNTH"));assert(live&&channel==6&&!vendor&&!load);command('0');command('n');assert(!strcmp(configuredName,"PineapplX_SYNTH"));assert(live&&channel==6&&!vendor&&!load);command('0');
reset();command('t');assert(live&&driverOn&&vendor&&channel==165);command('0');command('t');assert(live&&channel==165);command('6');assert(live&&!vendor&&channel==6);command('l');assert(live&&load&&!vendor);command('0');assert(!live&&!driverOn);
reset();command('t');failure=Band;command('6');assert(fault&&!driverOn);
for(Failure f:{Mac,Config,Start,Band,Channel,Marker,ClearMarker}){reset();failure=f;command('t');assert(fault&&!live&&!driverOn);}
reset();failPrimingStop=true;command('t');assert(fault&&!live&&driverOn);int priorStops=stopCalls;loop();assert(stopCalls>priorStops);failure=None;failPrimingStop=false;loop();assert(!driverOn);
reset();wrongChannel=true;command('t');assert(fault&&!live&&!driverOn);
reset();command('l');nowUs=2500;loop();assert(requested==1&&accepted==1&&!failed);failure=Send;nowUs=5000;loop();assert(fault&&!live&&!driverOn&&failed==1);
reset();command('l');failure=Pressure;nowUs=2500;loop();assert(live&&driverOn&&!fault&&requested==1&&failed==1&&backpressure==1&&accepted==0&&lastError==ESP_ERR_NO_MEM);failure=None;nowUs=5000;loop();assert(requested==2&&accepted==1&&failed==1);nowMs=120000;loop();assert(!live&&!driverOn);
reset();command('6');failure=Stop;command('0');assert(fault&&live&&driverOn);int previous=stopCalls;loop();assert(stopCalls>previous);failure=None;loop();assert(!live&&!driverOn);
reset();command('6');nowMs=120000;loop();assert(!live&&!driverOn);
reset();nowMs=UINT32_MAX-100;command('6');nowMs=119899;loop();assert(!live&&!driverOn);
}
'''
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);(p/'test.cpp').write_text(prefix+body+tests)
 subprocess.run(['c++','-std=c++17','-include','initializer_list','-I'+str(root/'src'),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('Production fixture control: roles, marker cleanup, errors, expiry, wrap and stop retries pass.')
