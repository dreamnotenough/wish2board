#include "memory.h"
/* 在 ARM 指令模拟器中运行的逻辑测试。外设状态由测试向量提供。 */
#include "control.h"
#define CHECK(x) do{ if(!(x)) return __LINE__; }while(0)
__attribute__((section(".entry"))) int check(int k,int seed){
    State s={.level=k};
    int x=0,n=0;
    CHECK(ohm(13200,26400,&x)==0&&x==1000);
    CHECK(ohm(2400,26400,&x)==0&&x==100);
    CHECK(ohm(17600,26400,&x)==0&&x==2000);
    CHECK(ohm(26400,26400,&x)==FAULT);
    CHECK(ohm(500,100,&x)==FAULT);
    CHECK(water(4000,&x)==0&&x==0);
    CHECK(water(20000,&x)==0&&x==1000);
    CHECK(water(0,&x)==FAULT);
    static const int h[]={100,300,350},t[]={-100,-50,-50},hi[]={900,1200,1000};
    CHECK(update(&s,1,h[k],100+100*k,0)==0);
    CHECK(update(&s,1,h[k]-1,100+100*k,0)==LOW);
    CHECK(update(&s,1,h[k],401+100*k,0)==HIGH);
    CHECK(update(&s,3,t[k],0,0)==0);
    CHECK(update(&s,3,hi[k],0,0)==0);
    CHECK(update(&s,3,hi[k]+1,0,0)==HIGH);
    CHECK(update(&s,3,-999,0,FAULT)==FAULT&&s.min==t[k]);
    CHECK(divround(-64*10,128)==-5);
    CHECK(!humid(&s,399-50*k,1,0)&&s.on);
    CHECK(!humid(&s,800-50*k,1,0)&&s.on);
    CHECK(!humid(&s,801-50*k,1,0)&&!s.on);
    CHECK(humid(&s,100,0,0)==DRY&&!s.on);
    CHECK(humid(&s,100,1,FAULT)==FAULT&&!s.on);
    const uint8_t crc[]={190,239};
    CHECK(crc8(crc)==146);
    CHECK(update(&s,5,501,0,0)==HIGH);
    s.time=1000;
    if(k){
        for(int i=0;i<300;i++)CHECK(!lamp(&s,1,1500));
        CHECK(!lamp(&s,1,1800));
        if(k==1){
            CHECK(lamp(&s,1,100)==333);
            CHECK(lamp(&s,1,100)==667);
            CHECK(lamp(&s,1,100)==1000);
            CHECK(lamp(&s,1,2100)==667);
            CHECK(lamp(&s,1,2100)==333);
            CHECK(lamp(&s,1,2100)==0);
        }
        s.active=s.present=s.empty=s.pwm=0;
    }
    for(int i=0;i<299;i++)lamp(&s,1,100);
    CHECK(!!s.pwm==!k);
    CHECK(lamp(&s,1,100)>0);
    for(int i=0;i<(k?899:599);i++)lamp(&s,0,100);
    CHECK(s.pwm&&lamp(&s,0,100)==0);
    CHECK(weigh(&s,500,'t',&x,&n)==UNCAL);
    CHECK(weigh(&s,500+seed*100000,'c',&x,&n)==0&&x==1000);
    CHECK(weigh(&s,500+seed*5000,'p',&x,&n)==0&&n==1);
    CHECK(weigh(&s,500+seed*15000,0,&x,&n)==0&&x==150&&n==3);
    CHECK(weigh(&s,8388607,0,&x,&n)==FAULT);
    CHECK(update(&s,8,1001,0,0)==HIGH);
    CHECK(update(&s,9,1001,0,0)==HIGH);
    s.code=1234;
    for(int i=0;i<16;i++)keypad(&s,'0');
    static const int timeout[]={600000,1200000,480000};
    CHECK(s.locked==timeout[k]);
    keypad(&s,'1');CHECK(s.digits==0&&!s.active);
    s.time=s.locked;keypad(&s,0);
    for(int i=1;i<=4;i++)keypad(&s,'0'+i);
    CHECK(s.active&&s.retries==0);
    keypad(&s,'A');
    for(int i=0;i<3;i++)CHECK(!keypad(&s,'1'));
    CHECK(keypad(&s,'1')&&s.code==1111&&!s.active);
    static const int near[]={100,50,20},hz[]={440,556,660};
    CHECK(sonic(&s,near[k]-1)==hz[k]);
    CHECK(sonic(&s,near[k]+10)==hz[k]);
    CHECK(!sonic(&s,near[k]+11));
    s.time=1000;
    static const int low[]={300,350,200},dark[]={120,180,300};
    CHECK(!plant(&s,low[k]-1,1,0,0)&&s.on);
    CHECK(plant(&s,0,0,0,0)==DRY&&!s.on);
    CHECK(plant(&s,0,1,0,1)==FAULT&&!s.on);
    for(int i=0;i<29+15*k;i++)plant(&s,0,1,0,0);
    CHECK(!s.on&&s.blocked);
    plant(&s,0,1,0,0);CHECK(!s.on);
    plant(&s,low[k]+400,1,0,0);CHECK(!s.blocked);
    s.dark=0;s.light=100;
    for(int i=0;i<dark[k]-1;i++)plant(&s,900,1,0,0);
    CHECK(!s.pwm);plant(&s,900,1,0,0);CHECK(s.pwm);
    s.light=1000;
    for(int i=0;i<30;i++)plant(&s,900,1,0,0);
    CHECK(!s.pwm);
    return 0;
}
