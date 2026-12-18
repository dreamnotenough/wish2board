/* STM32F103C8T6，保持复位后的 8 MHz 内部时钟。总线使用外部上拉。 */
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
static void report(const char *name,unsigned a,unsigned r,unsigned size){
    uint8_t val[2]={0,0};
    int ok=start(a*2)&&send_byte(r)&&start(2*a+1);
    for(unsigned j=0;ok && j<size;j++)ok=recv_byte(val+j,j+1==size);
    stop();print(name);put('=');
    if(!ok) put('!');
    else for(unsigned j=0;j<size;j++){
        put("0123456789ABCDEF"[val[j]>>4]);put("0123456789ABCDEF"[val[j]&15]);
    }
    put(' ');
}

/* 每一路独立计数，按键抖动不会阻塞别的键。高四位输入为低时按下。 */
typedef struct { uint8_t stable, count[4]; } KeyState;
static uint8_t next_keys(KeyState *state,uint8_t pins) {
    uint8_t down=(uint8_t)(~pins)>>4;
    for(unsigned i=0;i<4;i++) {
        uint8_t mask=1u<<i;
        if(!((down^state->stable)&mask))state->count[i]=0;
        else if(++state->count[i]>=3) {
            state->stable^=mask;
            state->count[i]=0;
        }
    }
    return 255u^state->stable;
}
static int scan_keys(KeyState *state) {
    uint8_t pins=255;
    int ok=start(64)&&send_byte(0)&&start(65)&&recv_byte(&pins,1);
    stop();
    if(!ok) {
        for(unsigned i=0;i<4;i++)state->count[i]=0;
        return 0;
    }
    return write2(32,1,next_keys(state,pins));
}
static void reset(void) {
    REG(0xe000edfc)|=1u<<24;
    REG(0xe0001000)|=1;
    REG(0x40021018)|=(1u<<14)|0x1c;
    REG(PORTA+4)=(REG(PORTA+4)&~0xf0u)|0xa0;
    REG(PORTB+16)=SCL|SDA;
    REG(PORTB)=(REG(PORTB)&0xffffff)|0x66000000;
    REG(PORTC+16)=1u<<13;
    REG(PORTC+4)=(REG(PORTC+4)&~0xf00000u)|0x200000;
    REG(UART+8)=833;
    REG(UART+12)=0x2008;
    delay(120000);
    REG(0x40021000)|=1u<<18;
    REG(0x40021000)|=1u<<16;
    delay(20000);
    write2(32,1,255); write2(32,3,240);
    KeyState keys={0};
    for(unsigned cycle=0;;cycle++){
        REG(PORTC+16)=(cycle&1)?(1u<<13):(1u<<29);
        print("B21 "); print(REG(0x40021000)&(1u<<17)?"HSE+ ":"HSE! ");
        report("TMP0",72,0,2);
        report("TMP1",73,0,2);
        report("IO",32,0,1);
        print("\r\n");
        int valid=1;
        for(unsigned i=0;i<80;i++){
            if(!scan_keys(&keys))valid=0;
            delay(10000);
        }
        if(!valid){
            print("KEY!\r\n");
            write2(32,1,255); write2(32,3,240);
        }
    }
}
static void fault(void) { for (;;) {} }
__attribute__((section(".vectors"),used))
const uintptr_t vectors[16]={0x20005000,(uintptr_t)reset,[2 ... 15]=(uintptr_t)fault};
