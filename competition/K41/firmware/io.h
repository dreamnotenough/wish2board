/* 复用 B22 的开漏总线与串口底层，适配 STM32F1 内部 8 MHz。 */
#include <stdint.h>
#define REG(addr) (*(volatile uint32_t *)(addr))
#define PORTA 0x40010800u
#define PORTB 0x40010c00u
#define PORTC 0x40011000u
#if LAB==11
#define UART 0x40004400u
#else
#define UART 0x40013800u
#endif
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
static void put(char c) {
    while (!(REG(UART)&128)) {}
    REG(UART+4)=(uint8_t)c;
}
static void print(const char *s) { while (*s) put(*s++); }

static __attribute__((unused)) int write3(unsigned a,unsigned r,unsigned x,unsigned y){
    int ok=start(a*2)&&send_byte(r)&&send_byte(x)&&send_byte(y);
    stop(); return ok;
}
static __attribute__((unused)) int write2(unsigned a,unsigned r,unsigned x){
    int ok=start(a*2)&&send_byte(r)&&send_byte(x);
    stop(); return ok;
}
