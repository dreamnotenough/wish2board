#pragma once
#include "logic.h"
static inline int clip(int v,int a,int b){return v<a?a:v>b?b:v;}
static inline int seconds_acc(int t,int dt){return clip(t+dt,0,3600000);}
static inline int lamp(State *s,int near,int lx){
    if(near){
        s->empty=0;s->present=seconds_acc(s->present,s->time);
        if(!s->level||s->present>=300000)s->active=1;
    }else{
        s->present=0;s->empty=seconds_acc(s->empty,s->time);
        if(s->empty>=(s->level?900000:600000))s->active=0;
    }
    int error=(s->level?1500:1000)-lx;
    if(!s->active)s->pwm=0;
    else if(s->level==1){
        if(error>0)s->pwm=s->pwm==0?333:s->pwm==333?667:1000;
        else if(error< -500)s->pwm=s->pwm==1000?667:s->pwm==667?333:0;
    }else if(error>5||error< -5)s->pwm=clip(s->pwm+clip(error/6,-60,60),0,1000);
    return s->pwm;
}
static inline int plant(State *s,int moisture,int wet,int cmd,int fault){
    static const int low[]={300,350,200},minutes[]={2,3,5};
    int target=low[s->level];
    if(cmd=='+')s->shift+=50;
    if(cmd=='-')s->shift-=50;
    s->shift=clip(s->shift,50-target,550-target);
    target+=s->shift;
    if(fault||!wet||moisture>=target+400){
        s->on=0;s->pump=0;
        if(!fault&&wet&&moisture>=target+400)s->blocked=0;
    }else if(!s->blocked && moisture<target)s->on=1;
    if(s->on){
        s->pump+=s->time;
        /* 给总线操作和刷新预留一秒。 */
        if(s->pump>=29000+15000*s->level){s->blocked=1;s->on=0;}
    }
    if(fault){s->pwm=s->dark=s->bright=0;}
    else if(s->light<500){
        s->bright=0;s->dark=seconds_acc(s->dark,s->time);
        if(s->dark>=minutes[s->level]*60000)s->pwm=clip(1000-2*s->light,150,1000);
    }else{
        s->dark=0;s->bright=seconds_acc(s->bright,s->time);
        if(s->bright>=30000)s->pwm=0;
    }
    return (fault?FAULT:0)|(wet?0:DRY)|(s->blocked?HIGH:0);
}
static inline int sonic(State *s,int cm){
    static const int near[]={100,50,20},freq[]={440,556,660};
    if(cm<near[s->level])s->on=1;
    if(cm>near[s->level]+10)s->on=0;
    return s->on?freq[s->level]:0;
}
static inline int keypad(State *s,int key){
    if(s->locked>0){
        s->locked=clip(s->locked-s->time,0,1200000);
        return 0;
    }
    if(key=='*'){s->active=s->digits=s->typed=s->editing=0;return 0;}
    if(key=='A'&&s->active){s->editing=1;s->digits=s->typed=0;return 0;}
    if(key<'0'||key>'9'||(s->active&&!s->editing))return 0;
    s->typed=s->typed*10+key-'0';
    if(++s->digits<4)return 0;
    int code=s->typed;
    s->digits=s->typed=0;
    if(s->editing){s->editing=s->active=0;s->code=code;return 1;}
    if(code==s->code){s->active=1;s->retries=0;}
    else if(++s->retries>3){
        static const int minutes[]={10,20,8};
        s->locked=60000*minutes[s->level];s->retries=0;
    }
    return 0;
}
