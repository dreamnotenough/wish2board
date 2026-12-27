/* STM32F1，内部 8 MHz，所有状态使用栈，禁止带初值的全局变量。 */
#include "io.h"
#define LAB 4
#define ZERO_COUNTS 0
#define SHUNT_MOHM 330
_Static_assert(SHUNT_MOHM>=300 && SHUNT_MOHM<=360 && ZERO_COUNTS>=-100 && ZERO_COUNTS<=100,"校准常量越界");
#define TICK REG(0xe0001004)
#define A 0x40004400u
#define B 0x40004800u
#define EACH for(int i=0;i<4;i++)
#define STOP_IF(x) do{if(x){ok=0;goto finish;}}while(0)
typedef struct {
    uint8_t pending[16],queued,lost;
    int count[2],length[2],errors[2],frames[2];
} Stats;
typedef struct {
    Stats stats;
    int alarm,min[4],max[4],sum[4],history[16][4],size,slot,step,scan,previous,stable[4],seen[4],presses[4];
    int64_t charge;
    int valid,last,peak,active,value;
    uint32_t timestamp,timeout;
} State;
void *memset(void *ptr,int ch,unsigned n){
    uint8_t *p=ptr;while(n--)*p++=ch;return ptr;
}
static inline void collect(Stats *s){
#if LAB==18
    unsigned sr=REG(UART);
    if(sr&47){
        int x=REG(UART+4)&255;
        if((sr&15)||s->queued==sizeof s->pending)s->lost=1;
        else s->pending[s->queued++]=x;
    }
#elif LAB==12
    for(int i=0;i<2;i++){
        unsigned port=i?B:A,st=REG(port);
        if(!(st&47))continue;
        int c=REG(port+4)&255;
        if(st&15){s->errors[i]++;s->length[i]=0;continue;}
        s->count[i]++;
        if(c=='\r'||c=='\n'){
            if(s->length[i])s->frames[i]++;
            s->length[i]=0;
        }else s->length[i]++;
    }
#else
    (void)s;
#endif
}
static void tx(unsigned port,char c,Stats *s){
    while(!(REG(port)&128))collect(s);
    REG(port+4)=(uint8_t)c;
}
static void number(unsigned p,int n,Stats *s){
    unsigned x=(unsigned)n;
    if(n<0){tx(p,'-',s);x=0u-x;}
    if(x>=10)number(p,(int)(x/10),s);
    tx(p,'0'+x%10,s);
}
static void frame(unsigned p,const int *v,int n,Stats *s){
    tx(p,'P',s);tx(p,'4',s);tx(p,'1',s);
    for(int i=0;i<n;i++){tx(p,',',s);number(p,v[i],s);}
    tx(p,'\r',s);tx(p,'\n',s);
}
static inline int rounded(int n,int d){return (n+(n<0?-d/2:d/2))/d;}
static inline int power(int *ma10,int *bus){
    int a,b;
    if(!word(64,2,&a)||(a&1)||!(a&2)||!word(64,1,&b))return 0;
    *ma10=(int16_t)b;*bus=(a>>3)*4;
    return 1;
}
static void reset(void){
    REG(0xe000edfc)|=1u<<24;REG(0xe0001000)|=1;
    REG(0x40021018)|=(1u<<14)|0x1c;
    REG(PORTA+4)=(REG(PORTA+4)&~0xf0u)|0xa0;
    REG(PORTB+16)=SCL|SDA;
    REG(PORTB)=(REG(PORTB)&0xffffff)|0x66000000;
    REG(PORTC+16)=1u<<13;
    REG(PORTC+4)=(REG(PORTC+4)&~0xf00000u)|0x200000;
    REG(UART+8)=833;REG(UART+12)=0x200c;
#if LAB==3||LAB==6||LAB==12||LAB==15
    REG(0x4002101c)|=3u<<17;
    REG(PORTA)=(REG(PORTA)&~0xf00u)|0xa00;
    REG(PORTB+4)=(REG(PORTB+4)&~0xf00u)|0xa00;
    for(unsigned p=A;p<=B;p+=1024){REG(p+8)=833;REG(p+12)=0x200c;}
#endif
    State s={0};
    delay(200000);
    for(int j=0;j<9;j++){set(SCL,0);clock_high();}
    stop();
#if LAB==1||LAB==6||LAB==15
    write2(72,1,96);write2(73,1,96);delay(300000);
#endif
    for(;;){
        uint32_t now=TICK,period=250;
        int data[20]={0},n=1,ok=1,a=0,b=0,c=0,d=0,command_byte=0;
        (void)a;(void)b;(void)c;(void)d;(void)command_byte;
        unsigned uart_status=REG(UART);
        if(uart_status&47){
            int ch=REG(UART+4)&255;
            if(uart_status&15)s.active=0;else command_byte=ch;
        }
        if(command_byte=='r')memset(&s,0,sizeof s);
#define OUT(x) do{data[n++]=(x);}while(0)
        /* INA219 每码 10 微伏。先扣除空载零点，再按实际分流电阻换算。 */
        if(!power(&a,&b)){s.valid=0;ok=0;goto finish;}
        int ua=rounded((a-ZERO_COUNTS)*10000,SHUNT_MOHM);
        if(ua>100000||ua<0||b>3300){s.valid=0;data[0]=2;goto finish;}
        int uw=rounded(ua*b,1000);
        uint32_t dt=now-s.timestamp;
        if(s.valid&&dt<8000000u)s.charge+=(int64_t)(s.last+uw)*dt;
        s.valid=1;s.timestamp=now;s.last=uw;
        if(uw>s.peak)s.peak=uw;
        OUT(ua);OUT(b);OUT(uw);OUT(s.peak);OUT((int)(s.charge/57600000000LL));
finish:
        if(!ok){data[0]=1;n=1;}
#if LAB==18
        if(!ok)s.active=0;
#endif
        REG(PORTC+16)=(!ok||s.alarm||data[0])?(1u<<29):(1u<<13);
        frame(UART,data,n,&s.stats);
#if LAB==18
        if(s.stats.lost){s.active=0;s.stats.lost=s.stats.queued=0;}
        int apply=0;
        for(int i=0;i<s.stats.queued;i++)apply|=parser(&s,s.stats.pending[i]);
        s.stats.queued=0;
        if(apply)continue;
#endif
        while(TICK-now<period*8000u){
#if LAB==18
            unsigned sr=REG(UART);
            if(sr&47){
                int ch=REG(UART+4)&255;
                if(sr&15)s.active=0;
                else if(parser(&s,ch))break;
            }
#else
            collect(&s.stats);
#endif
        }
    }
}
static void fault(void){for(;;){}}
__attribute__((section(".vectors"),used))
const uintptr_t vectors[16]={0x20002800,(uintptr_t)reset,[2 ... 15]=(uintptr_t)fault};
