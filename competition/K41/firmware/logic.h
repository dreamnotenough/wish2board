#pragma once
#include <stdint.h>
enum { LOW=1,HIGH=2,FAULT=4,DISPLAY=8,UNCAL=16,DRY=32 };
typedef struct {
    int time,present,empty,active,pwm,pump,blocked,dark,bright,shift,light,air,temp;
    int code,typed,digits,retries,editing,locked,lastkey,previous;
    unsigned char rtc[7];
    int level,min,max,valid,on,tared,zero,span,piece;
} State;
static inline int divround(int64_t n, int d){
    if(d<0){n=-n;d=-d;}
    return (int)((n+(n<0?-d/2:d/2))/d);
}
static inline int limits(int x,int lo,int hi){
    return x<lo?LOW:x>hi?HIGH:0;
}
static inline int ohm(int a,int ref,int *value){
    if(a<0 || ref<22000 || ref>28500 || ref-a<3000)return FAULT;
    *value=divround(1000LL*a,ref-a);
    return 0;
}
static inline int water(int a,int *value){
    if(a<3920 || a>20080)return FAULT;
    *value=divround(a-4000,16);
    if(*value<0)*value=0;
    if(*value>1000)*value=1000;
    return 0;
}
static inline int humid(State *s,int rh,int wet,int err){
    if(!wet)err|=DRY;
    if(err || rh>800-50*s->level)s->on=0;
    else if(rh<400-50*s->level)s->on=1;
    return err;
}
static inline int weigh(State *s,int raw,int cmd,int *value,int *count){
    if(raw>=8388607||raw<=-8388608)return FAULT;
    if(cmd=='t'){
        s->zero=raw;s->tared=1;s->valid=0;s->piece=0;
    }
    if(!s->tared)return UNCAL;
    int diff=raw-s->zero;
    if(cmd=='c'){
        s->valid=0;s->piece=0;
        s->span=(diff>=10000 || diff<=-10000)?diff:0;
    }
    if(!s->span)return UNCAL;
    *value=divround((int64_t)diff*1000,s->span);
    if(cmd=='p')s->piece=*value>0?*value:0;
    *count=s->piece && *value>0?divround(*value,s->piece):0;
    return 0;
}
static inline int update(State *s,int board,int value,int aux,int err){
    static const int range[13][3][2]={
      [1]={{100,300},{300,500},{350,600}},
      [2]={{100,1000},{200,1500},{300,2000}},
      [3]={{-100,900},{-50,1200},{-50,1000}},
      [7]={{0,5000},{1000,6000},{500,5500}},
      [5]={{0,300},{50,450},{80,500}},
      [9]={{0,1000},{0,1000},{0,1000}},
      [11]={{10,200},{10,200},{10,200}},
      [8]={{0,1000},{0,1000},{0,1000}}
    };
    if(err&(FAULT|UNCAL))return err;
    if(!s->valid || value<s->min)s->min=value;
    if(!s->valid || value>s->max)s->max=value;
    s->valid=1;
    int k=s->level;
    if(board==1)err|=limits(aux,100+100*k,400+100*k);
    if(board!=4&&board!=6&&board!=10&&board!=12)err|=limits(value,range[board][k][0],range[board][k][1]);
    return err;
}
static inline uint8_t crc8(const uint8_t *b){
    uint8_t c=255;
    for(int j=0;j<2;j++){
        c^=b[j];
        for(int i=0;i<8;i++)c=(c&128)?(c<<1)^49:c<<1;
    }
    return c;
}
