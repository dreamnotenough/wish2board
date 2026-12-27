/* 复用 B22 的开漏总线与串口底层，适配 STM32F1 内部 8 MHz。 */
#include <stdint.h>
#define REG(addr) (*(volatile uint32_t *)(addr))
#define PORTA 0x40010800u
#define PORTB 0x40010c00u
#define PORTC 0x40011000u
#define UART 0x40013800u
#define SCL 64u
#define SDA 128u
static void delay(unsigned us) {
    uint32_t t=REG(0xe0001004);
    while ((uint32_t)(REG(0xe0001004)-t)<8u*us) {}
}
static void set(unsigned pin,int hi) {
    REG(PORTB+16)=hi?pin:pin<<16;
    delay(5);
}
static int readpin(unsigned pin) { return (REG(PORTB+8)&pin)!=0; }
static int clock_high(void) {
    set(SCL,1);
    for (unsigned i=0;i<100;i++) {
        if (readpin(SCL)) return 1;
        delay(10);
    }
    return 0;
}
static void stop(void) {
    set(SCL,0); set(SDA,0); clock_high(); set(SDA,1);
}
static int send_byte(unsigned x) {
    for (int i=7;i>=0;i--) {
        set(SDA,(x>>i)&1);
        if (!clock_high()) return 0;
        set(SCL,0);
    }
    set(SDA,1);
    if (!clock_high()) return 0;
    int ok=!readpin(SDA);
    set(SCL,0);
    return ok;
}
static int start(unsigned addr) {
    set(SDA,1);
    if (!clock_high() || !readpin(SDA)) return 0;
    set(SDA,0); set(SCL,0);
    return send_byte(addr);
}
static int recv_byte(uint8_t *p,int last) {
    unsigned x=0;
    set(SDA,1);
    for (unsigned i=0;i<8;i++) {
        if (!clock_high()) return 0;
        x=(x<<1)|readpin(SDA);
        set(SCL,0);
    }
    set(SDA,last);
    if (!clock_high()) return 0;
    set(SCL,0); set(SDA,1);
    *p=x;
    return 1;
}

static __attribute__((unused)) int write3(unsigned a,unsigned r,unsigned x,unsigned y){
    int ok=start(a*2)&&send_byte(r)&&send_byte(x)&&send_byte(y);
    stop(); return ok;
}
static __attribute__((unused)) int write2(unsigned a,unsigned r,unsigned x){
    int ok=start(a*2)&&send_byte(r)&&send_byte(x);
    stop(); return ok;
}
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
static inline int adc(int index,int *v){
    int a=0x48+index/4,channel=index%4;
    int cfg=0xc383+(channel<<12);
    if(!write3(a,1,cfg>>8,cfg&255))return 0;
    for(int i=0;i<20;i++){
        int x;
        delay(1000);
        if(!word(a,1,&x) || (x&32767)!=(cfg&32767))return 0;
        if(x&32768)return word(a,0,v)&&*v<32768;
    }
    return 0;
}
