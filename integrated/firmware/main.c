/* 内部高速时钟 8 MHz，不切换时钟。 */
#include "display.h"
#include "memory.h"
static void number(int n){
    if(n<0){put('-');n=-n;}
    if(n>9)number(n/10);
    put('0'+n%10);
}
static void field(int n){put(',');number(n);}
static void serial(State *s,int v,int flags,int aux){
    static const char *const unit[]={"","cm10","ohm","C10","RH10","V100","lx","g","lx","C10","state","cm","RH10"};
    put('L');number(LAB);field(s->level+1);field(v);put(',');print(unit[LAB]);
    field(s->valid?s->min:0);field(s->valid?s->max:0);field(flags);field(aux);print("\r\n");
}
static void io_init(void){
    REG(0xe000edfc)|=1u<<24;
    REG(0xe0001000)|=1;
    REG(0x40021018)|=(1u<<14)|0x1c;
    REG(PORTA+4)=(REG(PORTA+4)&~0xf0u)|0xa0;
#if LAB==11
    REG(0x40021018)|=1u<<11;
    REG(0x4002101c)|=1u<<17;
    REG(PORTA)=(REG(PORTA)&~0xf00u)|0xa00;
#endif
    REG(PORTB+16)=SCL|SDA;
    REG(PORTB)=(REG(PORTB)&0xffffff)|0x66000000;
    REG(PORTC+16)=1u<<13;
    REG(PORTC+4)=(REG(PORTC+4)&~0xf00000u)|0x200000;
#if LAB==4 || LAB==12
    /* 低电平预置，PB0 推挽输出保持泵或雾化关闭。 */
    REG(PORTB+16)=1u<<16;
    REG(PORTB)=(REG(PORTB)&~15u)|2;
#endif
#if LAB==6 || LAB==12
    /* TIM1 CH1 在 PA8，经高有效驱动器输出 1 kHz PWM。 */
    REG(0x40021018)|=1u<<11;
    unsigned t=0x40012c00;
    REG(t)=0;REG(t+0x28)=7;REG(t+0x2c)=999;
    REG(t+0x34)=0;REG(t+0x18)=0x68;
    REG(t+0x20)=1;REG(t+0x44)=0x8000;REG(t+0x14)=1;
    REG(t)=1;REG(PORTA+4)=(REG(PORTA+4)&~15u)|0xa;
#endif
    REG(UART+8)=833; REG(UART+12)=0x200c;
    delay(120000);
    for(int i=0;i<9;i++){set(SCL,0);clock_high();}
    stop();
}
static int panel(void){
#if defined(CLASSIC) && (LAB==6 || LAB==10 || LAB==11)
    return lcd_init();
#elif !defined(CLASSIC) || LAB==12
    if(!oled_init())return 0;
    for(int i=0;i<8;i++)if(!oled_line(i,""))return 0;
#endif
    return 1;
}
#if LAB==6
/* 时钟停振标志置位时以编译时间启动。串口 T 后紧跟 YYMMDDhhmmss。 */
static int set_time(const char *t){
    int x[6];
    for(int i=0;i<6;i++){
        if(t[2*i]<'0'||t[2*i]>'9'||t[2*i+1]<'0'||t[2*i+1]>'9')return 0;
        x[i]=(t[2*i]-48)*10+t[2*i+1]-48;
    }
    int days[]={31,28+(x[0]%4==0),31,30,31,30,31,31,30,31,30,31};
    if(!x[1]||x[1]>12||!x[2]||x[2]>days[x[1]-1]||x[3]>23||x[4]>59||x[5]>59)return 0;
    int dow=5+x[2]+x[0]+(x[0]+3)/4;
    for(int i=0;i<x[1]-1;i++)dow+=days[i];
    int seq[]={x[5],x[4],x[3],dow%7+1,x[2],x[1],x[0]};
    int ok=start(0xd0)&&send_byte(0);
    for(int i=0;i<7&&ok;i++)ok=send_byte((seq[i]/10)*16+seq[i]%10);
    stop();
    return ok&&write2(0x68,14,4)&&write2(0x68,15,0);
}
static void serial_time(void){
    char t[12];
    uint32_t begin=REG(0xe0001004);
    for(int i=0;i<12;i++){
        while(!(REG(UART)&32))if(REG(0xe0001004)-begin>8000000)return;
        t[i]=REG(UART+4)&255;
    }
    set_time(t);
}
#endif
static void reset(void){
    io_init();
    State s={0};
    int ready=1;
#if LAB==1
    write2(0x4c,1,0x60);
#elif LAB==3 && !defined(TMP117)
    ready=write2(0x48,1,0x60);
    delay(300000);
#elif LAB==4
    mist(0);
#elif LAB==6
    drive(0,0);
    uint8_t os;
    if(receive(0x68,15,&os,1)&&(os&128))set_time(RTC_SEED);
#elif LAB==7
    ready=scale_init();
#elif LAB==10
    ready=read_code(&s.code);
#elif LAB==12
    drive(1,0);drive(0,0);
#endif
#if LAB==4 || LAB==6 || LAB==12
    /* 独立看门狗。仍须外接硬件联锁，不能靠软件确保断电。 */
    REG(0x40003000)=0x5555;
    REG(0x40003004)=5;
    REG(0x40003008)=1250;
    REG(0x40003000)=0xaaaa;REG(0x40003000)=0xcccc;
#endif
    int screen=panel();
    delay(250000);
    uint32_t last=REG(0xe0001004);
    for(unsigned cycle=0;;cycle++){
#if LAB==4 || LAB==6 || LAB==12
        REG(0x40003000)=0xaaaa;
#endif
        uint32_t now=REG(0xe0001004);
        s.time=(now-last)/8000;last+=8000u*s.time;
        int cmd=0;
        if(REG(UART)&0x28)cmd=REG(UART+4)&255;
#if LAB==6
        if(cmd=='T'){drive(0,0);serial_time();}
#endif
        if(cmd>='1'&&cmd<='3'&&s.level!=cmd-'1'){
            s.level=cmd-'1';s.valid=0;s.shift=0;
#if LAB==4 || LAB==11
            s.on=0;
#elif LAB==6
            s.pwm=s.active=s.present=s.empty=0;
#endif
        }
        if(cmd=='r')s.valid=0;
        int v=0,aux=0;
        int flags=sample(&s,cmd,&v,&aux,ready);
        flags=update(&s,LAB,v,aux,flags);
        if(!screen)screen=panel();
        if(!screen||!display(&s,v,flags,cycle,aux)){flags|=DISPLAY;screen=0;}
        REG(PORTC+16)=flags?(1u<<29):(1u<<13);
        serial(&s,v,flags,aux);
        delay(LAB==10?15000:LAB==11?60000:LAB==7?10000:180000);
    }
}
static void fault(void){for(;;){}}
__attribute__((section(".vectors"),used))
const uintptr_t vectors[16]={0x20002800,(uintptr_t)reset,[2 ... 15]=(uintptr_t)fault};
