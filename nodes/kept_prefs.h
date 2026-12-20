// The board's own storage, as nodes/kept.h asks for it.
//
// Arduino's Preferences answers "is this name there" with false both when it is not and when the storage
// could not be asked, and a number that could not be read comes back as the default. Those two questions go
// to the storage itself (nvs.h), which tells the three answers apart. Reading and writing stay with Preferences.
#pragma once
#include <Preferences.h>
#include <nvs.h>
#include "kept.h"

namespace nodekit {
struct PrefStore {
    Preferences& p;
    const char* space;                    // The name p was begun with.
    // The storage, opened to read. Absent: there is no such space, so nothing is kept in it.
    Look open(nvs_handle_t& h) {
        const esp_err_t e=nvs_open(space,NVS_READONLY,&h);
        return e==ESP_OK?Look::Present:e==ESP_ERR_NVS_NOT_FOUND?Look::Absent:Look::Error;
    }
    Look look(const char* name) {
        nvs_handle_t h;
        const Look there=open(h);
        if(there!=Look::Present)return there;
        nvs_type_t type;
        const esp_err_t e=nvs_find_key(h,name,&type);
        nvs_close(h);
        return e==ESP_OK?Look::Present:e==ESP_ERR_NVS_NOT_FOUND?Look::Absent:Look::Error;
    }
    Look word(const char* name,uint16_t& out) {
        out=0;
        nvs_handle_t h;
        const Look there=open(h);
        if(there!=Look::Present)return there;
        const esp_err_t e=nvs_get_u16(h,name,&out);
        nvs_close(h);
        if(e!=ESP_OK)out=0;
        return e==ESP_OK?Look::Present:e==ESP_ERR_NVS_NOT_FOUND?Look::Absent:Look::Error;
    }
    // A failed read cannot start a new block at zero. Only a missing count can.
    bool readCount(Counter& counter) {
        nvs_handle_t h;
        const Look there=open(h);
        if(there==Look::Error)return false;
        uint32_t top=0;
        if(there==Look::Present){
            const auto e=nvs_get_u32(h,"count",&top);
            nvs_close(h);
            if(e==ESP_ERR_NVS_NOT_FOUND)top=0;
            else if(e!=ESP_OK)return false;
        }
        counter.begin(top);
        return true;
    }
    size_t length(const char* name) {return p.getBytesLength(name);}
    size_t get(const char* name,void* out,size_t bytes) {return p.getBytes(name,out,bytes);}
    size_t put(const char* name,const void* in,size_t bytes) {return p.putBytes(name,in,bytes);}
    bool remove(const char* name) {
        const Look there=look(name);
        return there==Look::Absent || (there==Look::Present && p.remove(name));
    }
};
}
