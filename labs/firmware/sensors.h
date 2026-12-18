#pragma once
#include "logic.h"
#include "io.h"
static inline int receive(int a,int reg,uint8_t *b,int n){
    int ok=(reg<0 || (start(a*2) && send_byte(reg))) && start(a*2+1);
    for(int i=0;i<n&&ok;i++)ok=recv_byte(&b[i],i+1==n);
    stop();
    return ok;
}
static inline int command(int a,int cmd){
    int ok=start(a*2)&&send_byte(cmd);
    stop();
    return ok;
}
static inline int word(int a,int reg,int *v){
    uint8_t b[2];
    if(!receive(a,reg,b,2))return 0;
    *v=(b[0]<<8)|b[1];
    return 1;
}
static inline int adc(int channel,int *v){
    int cfg=0xc383+(channel<<12);
    if(!write3(0x48,1,cfg>>8,cfg&255))return 0;
    for(int i=0;i<20;i++){
        int x;
        delay(1000);
        if(!word(0x48,1,&x) || (x&32767)!=(cfg&32767))return 0;
        if(x&32768)return word(0x48,0,v)&&*v<32768;
    }
    return 0;
}
static inline int scale_init(void){
    const int a=0x2a;
    uint8_t b;
    if(!write2(a,0,1))return 0;
    delay(2000);
    if(!write2(a,0,0)||!write2(a,0,6))return 0;
    delay(10000);
    if(!receive(a,0,&b,1)||!(b&8))return 0;
    /* 增益 128，内部稳压 3.0 V，10 次每秒，通道 1。 */
    if(!write2(a,1,0x2f)||!write2(a,0,0x96)||!write2(a,2,0)||
       !write2(a,0x15,0x30)||!receive(a,0x1b,&b,1)||!write2(a,0x1b,b|128))return 0;
    delay(600000);
    if(!write2(a,2,4))return 0;
    for(int i=0;i<150;i++){
        delay(10000);
        if(!receive(a,2,&b,1))return 0;
        if(!(b&4))return !(b&8);
    }
    return 0;
}
static inline int scale_read(int *raw){
    int sum=0;
    for(int j=0;j<5;j++){
        uint8_t b[3];
        int i;
        for(i=0;i<30;i++){
            if(!receive(0x2a,0,b,1))return 0;
            if(b[0]&32)break;
            delay(10000);
        }
        if(i==30 || !receive(0x2a,0x12,b,3))return 0;
        int x=(b[0]<<16)|(b[1]<<8)|b[2];
        if(x==0x800000 || x==0x7fffff)return 0;
        sum+=x>=0x800000?x-0x1000000:x;
    }
    *raw=divround(sum,5);
    return 1;
}
static inline int mist(int on){
    /* 输出锁存器先写入，再改变方向，P4 低有效。 */
    if(!write2(0x20,1,on?0xee:0xff)||!write2(0x20,3,0xe0)){
        write2(0x20,1,0xff);
        return 0;
    }
    return 1;
}
#include "modules.h"
static int sample(State *s,int cmd,int *v,int *aux,int ready){
    int x;
    (void)s;(void)cmd;(void)v;(void)aux;(void)ready;(void)x;
#if LAB==1
    int temp;
    if(!adc(0,&x)||!word(0x4c,0,&temp))return FAULT;
    *aux=divround((int16_t)temp*10,256);
    return water(x,v);
#elif LAB==2
    int a=0,b=0;
    for(int i=0;i<8;i++){
        if(!adc(0,&x))return FAULT;
        a+=x;
        if(!adc(1,&x))return FAULT;
        b+=x;
    }
    return ohm(divround(a,8),divround(b,8),v);
#elif LAB==3
    if(!word(0x4b,15,&x)||(x&4095)!=0x117||!word(0x4b,0,&x)||x==0x8000)return FAULT;
    *v=divround((int16_t)x*10,128);
    return 0;
#elif LAB==4
    uint8_t port=255;
    int ok=air_read(s);
    if(ok)*v=s->air;
    int io=receive(0x20,0,&port,1);
    int err=humid(s,*v,!(port&32),io&&ok?0:FAULT);
    if(!mist(s->on)){s->on=0;err|=FAULT;}
    *aux=s->on;
    return err;
#elif LAB==7
    if(!ready||!scale_read(&x))return FAULT;
    return weigh(s,x,cmd,v,aux);
#elif LAB==8
    return lux(v)?0:FAULT;
#elif LAB==5
    uint8_t b[2];
    if(!command(0x4f,0)||!receive(0x4f,-1,b,2))return FAULT;
    *v=divround(b[1]*660,256);
    return 0;
#elif LAB==6
    uint8_t b,os;
    if(!lux(v)||!command(0x21,255)||!receive(0x21,-1,&b,1)||
       !receive(0x68,0,s->rtc,7)||!receive(0x68,15,&os,1)||(os&128)||
       (s->rtc[2]&64)){
        drive(0,0);s->active=s->present=s->pwm=0;return FAULT;
    }
    *aux=lamp(s,!(b&1),*v);
    return drive(0,*aux)?0:FAULT;
#elif LAB==9
    uint8_t b;
    if(!write2(0x60,5,0)||!receive(0x60,4,&b,1)||(b&16)||!word(0x60,0,&x))return FAULT;
    *v=divround((int16_t)x*10,16);
    return 0;
#elif LAB==10
    if(!ready||!read_key(&x)){
        s->active=s->digits=s->editing=s->typed=0;
        write2(32,1,255);return FAULT;
    }
    int edge=0;
    if(x==s->previous){
        if(x==0)s->lastkey=0;
        else if(!s->lastkey){edge=x;s->lastkey=x;}
    }
    s->previous=x;
    if(keypad(s,edge)&&!store_code(s->code)){
        s->code=-1;write2(32,1,255);return FAULT;
    }
    *v=s->locked?2:s->active;*aux=(s->locked+999)/1000;
    if(!write2(32,1,s->active?254:255)||!write2(32,3,240))return FAULT;
    return s->code<0?FAULT:0;
#elif LAB==11
    if(!write2(0x70,0,81)){tone(0);return FAULT;}
    delay(75000);
    if(!word(0x70,2,&x)||!x||x==65535){tone(0);return FAULT;}
    *v=x;*aux=sonic(s,x);tone(*aux);
    return *aux?LOW:0;
#elif LAB==12
    int level=30000;
    int ok=adc(0,&x)&&adc(1,&level)&&air_read(s)&&lux(&s->light)&&x>=3200&&x<=25000;
    if(ok)*v=clip(divround((20000-x)*1000,13600),0,1000);
    int err=plant(s,*v,level<4000,cmd,!ok);
    if(!drive(1,s->on*1000)||!drive(0,s->pwm)){
        s->on=0;drive(1,0);drive(0,0);err|=FAULT;
    }
    *aux=s->on;
    return err;
#else
#error "未支持该板号"
#endif
}
