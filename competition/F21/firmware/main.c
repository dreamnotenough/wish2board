/* STM32F1，内部 8 MHz，所有状态使用栈，禁止带初值的全局变量。 */
#include "io.h"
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
    tx(p,'S',s);tx(p,'0'+LAB/10,s);tx(p,'0'+LAB%10,s);
    for(int i=0;i<n;i++){tx(p,',',s);number(p,v[i],s);}
    tx(p,'\r',s);tx(p,'\n',s);
}
static inline int rounded(int n,int d){return (n+(n<0?-d/2:d/2))/d;}
static inline int mv(int raw){return rounded(raw,8);}
static inline int magnitude(int x){return x<0?-x:x;}
static inline int temps(int *x,int *y){
    int a,b;
    if(!word(72,0,&a)||!word(73,0,&b))return 0;
    *x=rounded((int16_t)a*100,256);*y=rounded((int16_t)b*100,256);return 1;
}
static inline int power(int *ma10,int *bus){
    int a,b;
    if(!word(64,2,&a)||(a&1)||!(a&2)||!word(64,1,&b))return 0;
    *ma10=(int16_t)b;*bus=(a>>3)*4;
    return 1;
}
static inline int dac(int channel,int value){
    if(value<0||value>3000)return 0;
    int code=rounded(value*4096,3300);
    return write2(76+channel,code>>8,code&255);
}
static inline int lights(int bits){
    return write2(32,1,255^bits)&&write2(32,3,240);
}
static inline int buttons(State *s,int *pressed){
    uint8_t v;
    if(!receive(32,0,&v,1))return 0;
    *pressed=0;
    EACH {
        int now=!(v&(16u<<i));
        if(s->stable[i]==now)s->seen[i]=0;
        else if(++s->seen[i]==3){
            s->stable[i]=now;s->seen[i]=0;
            if(now)s->presses[i]++;
        }
        *pressed|=s->stable[i]<<i;
    }
    return 1;
}
static inline int parser(State *s,int c){
    if(c=='V'){s->active=1;s->value=0;}
    else if(c>='0'&&c<='9'&&s->active>0&&s->active<5){
        s->active++;s->value=s->value*10+c-'0';
    }else if(c=='\r'||c=='\n'){
        int good=s->active>1&&s->value<=3000;
        s->active=0;
        if(good){s->last=s->value;s->timeout=TICK;return 1;}
    }else s->active=0;
    return 0;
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
#if LAB==1
        STOP_IF(!temps(&a,&b));c=magnitude(a-b);
        if(c>=500)s.alarm=1;
        if(c<=400)s.alarm=0;
        STOP_IF(!lights(s.alarm?15:0));OUT(a);OUT(b);OUT(c);OUT(s.alarm);
#elif LAB==2
        int raw[4];
        EACH STOP_IF(!adc(i,&raw[i]));
        EACH {
            int x=mv(raw[i]);
            if(!s.size||x<s.min[i])s.min[i]=x;
            if(!s.size||x>s.max[i])s.max[i]=x;
            s.sum[i]+=x-s.history[s.slot][i];s.history[s.slot][i]=x;
            OUT(x);OUT(rounded(s.sum[i],s.size<16?s.size+1:16));OUT(mv(raw[i&~1])-mv(raw[i|1]));OUT(s.max[i]-s.min[i]);
        }
        if(s.size<16)s.size++;
        s.slot=(s.slot+1)%16;
#elif LAB==3
        for(unsigned p=A;p<=B;p+=1024){
            if(REG(p)&47)(void)REG(p+4);
            int token=(p==A?85:170)^s.step;
            tx(p,token,&s.stats);delay(3500);
            int sr=REG(p),good=(sr&47)==32&&(REG(p+4)&255)==(unsigned)token;
            OUT(good);
        }
        s.step^=255;
#elif LAB==4||LAB==8||LAB==13||LAB==17
        if(!power(&a,&b)){s.valid=0;ok=0;goto finish;}
        OUT(a);OUT(b);
#if LAB==4
        if(s.valid)s.charge+=(int64_t)(s.last+a)*(uint32_t)(now-s.timestamp);
        s.valid=1;s.timestamp=now;s.last=a;
        OUT((int)(s.charge/576000000LL));
#elif LAB==8
        c=rounded(a*b,10000);
        if(!s.valid||c>s.peak)s.peak=c;
        s.valid=1;OUT(c);OUT(s.peak);
#elif LAB==13
        STOP_IF(!adc(0,&c)||!adc(1,&d)||a<100||a>1000||c<d||c>26400);
        OUT(rounded((c-d)*1250,a));
#else
        if(magnitude(a)>=800)s.alarm=1;
        if(magnitude(a)<=700)s.alarm=0;
        OUT(s.alarm);
#endif
        if(magnitude(a)>1000)data[0]=2;
#elif LAB==5
        EACH {
            STOP_IF(!adc(i,&a));b=mv(a);OUT(b);
            if(b>2500)s.alarm|=1<<i;
            if(b<2400)s.alarm&=~(1<<i);
        }
        STOP_IF(!lights(s.alarm));OUT(s.alarm);
#elif LAB==6||LAB==15
        period=LAB==15?1000:100;
        STOP_IF(!temps(&a,&b));OUT(a);OUT(b);
        for(unsigned p=A;p<=B;p+=1024){
            if(LAB==15||((REG(p)&47)==32&&(REG(p+4)&255)=='?'))frame(p,data,n,&s.stats);
        }
#elif LAB==7
        if(command_byte=='g'){s.scan=1;s.step=0;}
        if(command_byte=='x')s.scan=0;
        a=s.scan?s.step*250:0;b=s.scan?3000-a:0;
        if(!dac(0,a)||!dac(1,b)){s.scan=0;dac(0,0);dac(1,0);ok=0;goto finish;}
        OUT(a);OUT(b);
        if(s.scan&&++s.step>12)s.scan=0;
#elif LAB==9||LAB==10||LAB==14
        period=10;
        if(!buttons(&s,&a)){
#if LAB==9
            dac(0,0);
#endif
            ok=0;goto finish;
        }
        if(!lights(a)){
#if LAB==9
            dac(0,0);
#endif
            ok=0;goto finish;
        }
        OUT(a);
#if LAB==9
        b=a==1?500:a==2?1000:a==4?2000:a==8?3000:0;
        STOP_IF(!dac(0,b));OUT(b);
#elif LAB==10
        EACH OUT(s.presses[i]);
#else
        OUT(a^s.previous);s.previous=a;
#endif
#elif LAB==11
        STOP_IF(!adc(0,&a)||!adc(1,&b)||b<22000||b>28000||b-a<3000);
        c=rounded(a*1000,b-a);OUT(c);OUT(c<100||c>2000);
#elif LAB==12
        for(int j=0;j<2;j++){OUT(s.stats.count[j]);OUT(s.stats.frames[j]);OUT(s.stats.errors[j]);}
        period=1000;
#elif LAB==16
        a=32768;b=-1;
        for(int i=0;i<8;i++){
            int x;
            STOP_IF(!adc(i,&x));OUT(mv(x));
            if(x<a){a=x;c=i;}
            if(x>b){b=x;d=i;}
        }
        OUT(c);OUT(d);OUT(mv(b-a));
#elif LAB==18
        if(command_byte)parser(&s,command_byte);
        if(TICK-s.timeout>=80000000u)s.last=0;
        if(!dac(0,s.last)){s.last=0;dac(0,0);ok=0;goto finish;}
        OUT(s.last);
#else
#error 选择正确板号
#endif
        if(!ok)goto finish;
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
