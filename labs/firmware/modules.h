#pragma once
#include "control.h"
static inline int lux(int *v){
    int x;
    if(!command(0x23,1)||!command(0x23,0x20))return 0;
    delay(190000);
    if(!word(0x23,-1,&x)||x==65535)return 0;
    *v=divround(x*5,6);
    return 1;
}
static inline int drive(int pin,int duty){
    const int addr=0x41;
    int base=6+4*pin;
    int n=duty>=1000?4095:duty*4096/1000;
    /* 依赖 PCA9685 上电默认非反相模式，禁止广播地址。 */
    if(!write2(addr,0,0x20))return 0;
    delay(600);
    int ok=start(2*addr)&&send_byte(base)&&send_byte(0)&&send_byte(0)
       &&send_byte(n&255)&&send_byte(duty?n>>8:16);
    stop();
    return ok;
}
static inline int air_read(State *s){
    uint8_t b[6];
    if(!write2(0x44,0x24,0))return 0;
    delay(18000);
    if(!receive(0x44,-1,b,6)||crc8(b)!=b[2]||crc8(b+3)!=b[5])return 0;
    s->air=divround(((b[3]<<8)|b[4])*1000,65535);
    s->temp=divround(((b[0]<<8)|b[1])*1750,65535)-450;
    return 1;
}
static inline int read_key(int *key){
    const char *keys="123A456B789C*0#D";
    *key=0;
    for(int i=0;i<4;i++){
        uint8_t b;
        if(!command(0x21,255^(1<<i))||!receive(0x21,-1,&b,1))return 0;
        for(int j=0;j<4;j++)if(!(b&(16<<j))){
            if(*key){*key=-1;return 1;}
            *key=keys[i*4+j];
        }
    }
    return command(0x21,255);
}
static inline int read_code(int *code){
    uint8_t b[4];
    if(!receive(0x50,0,b,4))return 0;
    if((b[0]&b[1]&b[2]&b[3])==255){*code=1234;return 1;}
    if(b[2]!=crc8(b)||b[3]!=0x56)return 0;
    *code=b[0]*256+b[1];
    return *code<=9999;
}
static inline int store_code(int code){
    uint8_t b[2]={code>>8,code&255};
    int ok=start(0xa0)&&send_byte(0)&&send_byte(b[0])&&send_byte(b[1])
        &&send_byte(crc8(b))&&send_byte(0x56);
    stop();
    delay(10000);
    int check;
    return ok&&read_code(&check)&&check==code;
}
static inline void tone(int freq){
    const unsigned t=0x40012c00;
    if(!freq){REG(t+0x20)=0;REG(t)=0;return;}
    if(REG(t)&&REG(t+0x2c)==8000000u/freq-1)return;
    REG(t)=0;REG(t+0x28)=0;REG(t+0x2c)=8000000u/freq-1;
    REG(t+0x38)=4000000u/freq;REG(t+0x18)=0x6800;
    REG(t+0x44)=0x8000;REG(t+0x20)=0x10;REG(t+0x14)=1;REG(t)=1;
}
