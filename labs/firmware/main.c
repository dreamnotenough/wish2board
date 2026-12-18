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
    REG(UART+8)=833; REG(UART+12)=0x200c;
    delay(120000);
    for(int i=0;i<9;i++){set(SCL,0);clock_high();}
    stop();
}
static int panel(void){
#if LAB==6 || LAB==10 || LAB==11
    return lcd_init();
#elif LAB==12
    if(!oled_init())return 0;
    for(int i=0;i<8;i++)if(!oled_line(i,""))return 0;
#endif
    return 1;
}
static void reset(void){
    io_init();
    State s={0};
    int ready=1;
#if LAB==1
    write2(0x4c,1,0x60);
#elif LAB==4
    mist(0);
#elif LAB==6
    drive(0,0);
#elif LAB==7
    ready=scale_init();
#elif LAB==10
    ready=read_code(&s.code);
#elif LAB==12
    drive(1,0);drive(0,0);
#endif
    int screen=panel();
    delay(250000);
    uint32_t last=REG(0xe0001004);
    for(unsigned cycle=0;;cycle++){
        uint32_t now=REG(0xe0001004);
        s.time=(now-last)/8000;last+=8000u*s.time;
        int cmd=0;
        if(REG(UART)&0x28)cmd=REG(UART+4)&255;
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
