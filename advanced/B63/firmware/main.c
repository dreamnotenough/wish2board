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

/* ADS1115，单次转换。先核对 OS 和配置回读，再读取转换寄存器。 */
static void sample_adc(const char *label,unsigned address,uint8_t config) {
    if(!write3(address,1,config,131)) {
        print(label); print("=WRITE! "); return;
    }
    for(unsigned attempt=0;attempt<20;attempt++) {
        delay(1000);
        uint8_t hi=0,lo=0;
        int ok=start(address*2)&&send_byte(1)&&start(address*2+1)
            &&recv_byte(&hi,0)&&recv_byte(&lo,1);
        stop();
        if(!ok) { print(label); print("=READ! "); return; }
        if((hi&127)!=(config&127)||lo!=131) {
            print(label); print("=CONFIG! "); return;
        }
        if(hi&128) { report(label,address,0,2); return; }
    }
    print(label); print("=TIMEOUT! ");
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
    REG(0x4002101c)|=(3u<<17);
    REG(PORTA)=(REG(PORTA)&~0xf00u)|0xa00;
    REG(PORTB+4)=(REG(PORTB+4)&~0xf00u)|0xa00;
    for(unsigned p=0x40004400;p<=0x40004800;p+=1024){REG(p+8)=833; REG(p+12)=0x200c;}
    for(unsigned cycle=0;;cycle++){
        REG(PORTC+16)=(cycle&1)?(1u<<13):(1u<<29);
        print("B63 "); print(REG(0x40021000)&(1u<<17)?"HSE+ ":"HSE! ");
        sample_adc("A0",72,195);
        sample_adc("A1",72,211);
        sample_adc("A2",72,227);
        sample_adc("A3",72,243);
        print(write2(76,0,0)?"DAC0=0 ":"DAC0! ");
        write2(32,1,255u^(1u<<(cycle&3u))); report("IO",32,0,1);
        for(unsigned p=0x40004400;p<=0x40004800;p+=1024){if(REG(p)&128)REG(p+4)=85; delay(2000); print(((REG(p)&32)&&REG(p+4)==85)?"RS=55 ":"RS? ");}
        print("\r\n");
        delay(1000000);
    }
}
static void fault(void) { for (;;) {} }
__attribute__((section(".vectors"),used))
const uintptr_t vectors[16]={0x20005000,(uintptr_t)reset,[2 ... 15]=(uintptr_t)fault};
