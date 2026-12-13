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
static uint8_t crc(const uint8_t *p) {
    uint8_t c=255;
    for (int i=0;i<2;i++) {
        c^=p[i];
        for (int j=0;j<8;j++) c=(uint8_t)((c<<1)^((c&128)?0x31:0));
    }
    return c;
}
static int sample(int *t,int *h) {
    uint8_t data[6];
    int ok=start(0x88)&&send_byte(0x24)&&send_byte(0);
    stop();
    if (!ok) return 0;
    delay(20000);
    ok=start(0x89);
    for (int i=0;i<6 && ok;i++) ok=recv_byte(data+i,i==5);
    stop();
    if (!ok || crc(data)!=data[2] || crc(data+3)!=data[5]) return 0;
    *t=(((data[0]*256+data[1])*1750+32767)/65535)-450;
    *h=((data[3]*256+data[4])*1000+32767)/65535;
    return 1;
}
static void put(char c) {
    while (!(REG(UART)&128)) {}
    REG(UART+4)=(uint8_t)c;
}
static void print(const char *s) { while (*s) put(*s++); }
static void number(int x) {
    if (x<0) { put('-'); x=-x; }
    if (x>=1000) put('0'+x/1000);
    if (x>=100) put('0'+x/100%10);
    put('0'+x/10%10); put('.'); put('0'+x%10);
}
/* 显示两行十分位读数，纵向每页八点，左上为原点。 */
static int commands(const uint8_t *p,int n) {
    int ok=start(0x78)&&send_byte(0);
    for (int i=0;i<n && ok;i++) ok=send_byte(p[i]);
    stop(); return ok;
}
static void display(int t,int h,int valid) {
    static const uint8_t init[]={0xae,0xd5,0x80,0xa8,63,0xd3,0,0x40,0x8d,0x14,0x20,2,0xa1,0xc8,0xda,0x12,0x81,0x75,0xd9,0xf1,0xdb,0x40,0xa4,0xa6};
    static const uint8_t shapes[]={63,6,91,79,102,109,125,7,127,111};
    if (!commands(init,sizeof init)) return;
    for (int page=0;page<8;page++) {
        uint8_t pos[]={0xb0+page,0,16};
        if (!commands(pos,3)) return;
        int value=page<4?t:h;
        int x=value<0?-value:value;
        int mask[5]={value<0?64:0,x>=1000?shapes[x/1000]:0,x>=100?shapes[x/100%10]:0,shapes[x/10%10],shapes[x%10]};
        int ok=start(0x78)&&send_byte(64);
        for (int col=0;col<128 && ok;col++) {
            unsigned pixels=0;
            int j=col/24,u=col%24;
            int m=j>=5?0:valid?mask[j]:64;
            for (int bit=0;bit<8;bit++) {
                int y=(page%4)*8+bit;
                int line=y<4?1:(y>=13 && y<=15)?64:(y>=25 && y<=27)?8:0;
                int side=(u<3?(y<14?32:16):u>=13 && u<16?(y<14?2:4):0);
                if ((u<16 && (m&line)) || (y>=2 && y<27 && (m&side)) ||
                    (valid && j==3 && u>=18 && u<=21 && y>=24 && y<=27)) pixels|=1u<<bit;
            }
            ok=send_byte(pixels);
        }
        stop();
        if (!ok) return;
    }
    static const uint8_t on[]={0xaf};
    commands(on,1);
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
    for (int i=0;i<9 && !readpin(SDA);i++) { set(SCL,0); clock_high(); }
    stop();
    for (;;) {
        int t=0,h=0,ok=sample(&t,&h);
        REG(PORTC+16)=ok?1u<<13:1u<<29;
        if (ok) {
            print("T="); number(t); print(" C  RH="); number(h); print(" %\r\n");
        } else print("SHT30 ERR\r\n");
        display(t,h,ok);
        delay(1000000);
    }
}
static void fault(void) { for (;;) {} }
__attribute__((section(".vectors"),used))
const uintptr_t vectors[16]={0x20005000,(uintptr_t)reset,[2 ... 15]=(uintptr_t)fault};
