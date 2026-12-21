#pragma once
#include "sensors.h"
static inline int led(int n,int dp,int flags){
    static const uint8_t glyph[]={63,6,91,79,102,109,125,7,127,111};
    uint8_t seg[5]={0};
    int m=n<0?-n:n;
    if((flags&(FAULT|UNCAL))||m>9999||(n<0&&m>999)){
        seg[0]=seg[1]=seg[3]=seg[4]=64;
    }else{
        for(int j=0;j<4;j++){
            int i=j<2?4-j:3-j;
            if(j<=dp||m){seg[i]=glyph[m%10];m/=10;}
            else if(n<0){seg[i]=64;break;}
        }
        if(dp)seg[dp==1?3:1]|=128;
    }
    if(flags)seg[2]=2;
    if(!command(0x70,0x21)||!command(0x70,0x81)||!command(0x70,0xe3))return 0;
    int ok=start(0xe0)&&send_byte(0);
    for(int i=0;ok&&i<8;i++)ok=send_byte(i<5?seg[i]:0)&&send_byte(0);
    stop();return ok;
}
static inline int nibble(int data){
    return command(0x27,data|8)&&command(0x27,data|12)&&command(0x27,data|8);
}
static inline int lcd(int n,int rs){
    return nibble((n&240)|rs)&&nibble(((n&15)<<4)|rs);
}
static inline int lcd_init(void){
    for(int i=0;i<3;i++){if(!nibble(48))return 0;delay(6000);}
    if(!nibble(32)||!lcd(0x28,0)||!lcd(12,0)||!lcd(6,0)||!lcd(1,0))return 0;
    delay(3000);return 1;
}
static inline void digits(char *p,unsigned n,int width){
    for(int i=width-1;i>=0;i--){p[i]='0'+n%10;n/=10;}
}
static inline int lines(const char *a,const char *b){
    for(int i=0;i<2;i++){
        if(!lcd(i?192:128,0))return 0;
        const char *p=i?b:a;
        for(int j=0;j<16;j++)if(!lcd(*p?*p++:' ',1))return 0;
    }
    return 1;
}
static inline int oled_send(int mode,const uint8_t *p,int n){
    int ok=start(0x78)&&send_byte(mode);
    for(int i=0;ok&&i<n;i++)ok=send_byte(p[i]);
    stop();return ok;
}
static inline int oled_init(void){
    static const uint8_t init[]={0xae,0xd5,0x80,0xa8,63,0xd3,0,0x40,0x8d,0x14,0x20,2,0xa1,0xc8,
                              0xda,0x12,0x81,0x87,0xd9,0xf1,0xdb,0x40,0xa4,0xa6,0xaf};
    return oled_send(0,init,sizeof(init));
}
/* 只编码界面需要的字形。 */
static inline const uint8_t *font(char c){
    static const char alphabet[]="0123456789- .%ACDEFHILMOPRSTUWBGKNYXVZ:*?";
    static const uint8_t glyph[][5]={
      {62,81,73,69,62},{0,66,127,64,0},{98,81,73,73,70},{34,65,73,73,54},
      {24,20,18,127,16},{39,69,69,69,57},{62,73,73,73,50},{1,113,9,5,3},
      {54,73,73,73,54},{38,73,73,73,62},{8,8,8,8,8},{0},{0,96,96,0,0},{99,19,8,100,99},
      {126,9,9,9,126},{62,65,65,65,34},{127,65,65,34,28},{127,73,73,73,65},{127,9,9,9,1},
      {127,8,8,8,127},{0,65,127,65,0},{127,64,64,64,64},{127,2,4,2,127},{62,65,65,65,62},
      {127,9,9,9,6},{127,9,25,41,70},{38,73,73,73,50},{1,1,127,1,1},{63,64,64,64,63},{63,64,56,64,63},
      {127,73,73,73,54},{62,65,73,73,122},{127,8,20,34,65},{127,2,4,8,127},
      {3,4,120,4,3},{99,20,8,20,99},{31,32,64,32,31},{97,81,73,69,67},
      {0,54,54,0,0},{20,8,62,8,20},{2,1,81,9,6}
    };
    for(int i=0;alphabet[i];i++)if(c==alphabet[i])return glyph[i];
    return glyph[11];
}
static inline int oled_line(int page,const char *p){
    uint8_t cmd[]={176+page,0,16};
    if(!oled_send(0,cmd,3))return 0;
    uint8_t row[128]={0};
    for(int i=0;i<20&&p[i];i++){
        const uint8_t *g=font(p[i]);
        for(int j=0;j<5;j++)row[6*i+j]=g[j];
    }
    return oled_send(64,row,128);
}
static inline int classic_display(State *s,int v,int flags,int cycle,int aux){
    (void)s;(void)v;(void)cycle;(void)aux;
#if LAB==1
    int page=(cycle/6)%3;
    return led(page==1?s->min:page==2?s->max:v,1,flags);
#elif LAB==6 || LAB==10 || LAB==11
    if(flags&FAULT)return lines("SENSOR ERROR","CHECK BUS");
#if LAB==6
    char a[]="20xx-xx-xx xx:xx",b[]="00000lx PWM 000%";
    int idx[]={6,5,4,2,1},pos[]={2,5,8,11,14};
    for(int i=0;i<5;i++){unsigned x=s->rtc[idx[i]]&127;digits(a+pos[i],10*(x>>4)+(x&15),2);}
    digits(b,v,5);digits(b+12,aux/10,3);
    return lines(a,b);
#elif LAB==10
    char b[]="                ";
    if(v==2){digits(b,aux,4);return lines("WAIT (s)",b);}
    for(int i=0;i<s->digits;i++)b[i]='*';
    return lines(s->editing?"NEW PIN":s->active?"OPEN A:SET *:END":"ENTER PIN",b);
#else
    char a[]="RANGE 00000 cm",b[]="BEEP 000 Hz";
    digits(a+6,v,5);digits(b+5,aux,3);
    return lines(a,b);
#endif
#elif LAB==12
    char a[]="SOIL 000% AIR 000%",b[]="TEMP -000C 00000L",c[]="PUMP 0 LAMP 000%";
    digits(a+5,v/10,3);digits(a+14,s->air/10,3);
    if(s->temp>=0)b[5]=' ';
    digits(b+6,(s->temp<0?-s->temp:s->temp)/10,3);digits(b+11,s->light,5);
    digits(c+5,s->on,1);digits(c+12,s->pwm/10,3);
    return oled_line(0,a)&&oled_line(2,b)&&oled_line(4,c)&&oled_line(6,
        flags&FAULT?"ERROR":flags&DRY?"WATER LOW":s->blocked?"TIME LIMIT":"AUTO");
#elif LAB==7
    return led(aux>0&&(cycle/4)%2?aux:v,0,flags);
#elif LAB==8
    /* 超过四位时改用 0.1 klx。 */
    return v>9999?led(divround(v,100),1,flags):led(v,0,flags);
#else
    return led(v,LAB==5?2:LAB==2?0:1,flags);
#endif
}

static inline int metric(int page,const char *tag,int value,int decimals,const char *units){
    char text[21]={0};int i=0;
    while(*tag&&i<9)text[i++]=*tag++;
    text[i++]=' ';
    if(value<0){text[i++]='-';value=-value;}
    int width=1;
    for(int t=value;t>=10;t/=10)width++;
    if(width<=decimals)width=decimals+1;
    char num[12];
    digits(num,value,width);
    for(int j=0;j<width&&i<19;j++){
        if(decimals && j==width-decimals)text[i++]='.';
        text[i++]=num[j];
    }
    while(*units&&i<20)text[i++]=*units++;
    return oled_line(page,text);
}
static inline int display(State *s,int v,int flags,int cycle,int aux){
#ifdef CLASSIC
    return classic_display(s,v,flags,cycle,aux);
#else
    static const char *const unit[] __attribute__((unused))={"","CM","OHM","C","%","V","LX","G","LX","C","","CM","%"};
    static const uint8_t decimal[] __attribute__((unused))={0,1,0,1,1,2,0,0,0,1,0,0,1};
    (void)cycle;(void)aux;(void)v;(void)s;
    const char *message=flags&FAULT?"SENSOR ERROR":flags&UNCAL?"TARE THEN CAL":flags&DRY?"WATER LOW":
        flags&HIGH?(LAB==12?"TIME LIMIT":"HIGH"):flags&LOW?"LOW":"OK";
    char status[]="L00  MODE 1";
    digits(status+1,LAB,2);
    status[10]='1'+s->level;
    if(flags&(FAULT|UNCAL))
        return oled_line(0,status)&&oled_line(2,message)&&oled_line(4,"")&&oled_line(6,"");
#if LAB==12
    return classic_display(s,v,flags,cycle,aux);
#elif LAB==10
    char code[]="----";
    for(int i=0;i<s->digits;i++)code[i]='*';
    return oled_line(0,status)&&oled_line(2,s->locked?"LOCKED":s->editing?"NEW PIN":s->active?"OPEN A:SET *:END":"ENTER PIN")
        &&oled_line(4,code)&&metric(6,"WAIT",aux,0,"S");
#elif LAB==6
    char line[]="20xx-xx-xx xx:xx";
    int idx[]={6,5,4,2,1},pos[]={2,5,8,11,14};
    for(int i=0;i<5;i++){unsigned x=s->rtc[idx[i]]&127;digits(line+pos[i],10*(x>>4)+(x&15),2);}
    return oled_line(0,status)&&metric(2,"LIGHT",v,0,"LX")&&metric(4,"PWM",aux,1,"%")&&oled_line(6,line);
#else
    if(!oled_line(0,status)||!metric(2,"NOW",v,decimal[LAB],unit[LAB]))return 0;
#if LAB==7
    return metric(4,"PARTS",aux,0,"")&&oled_line(6,message);
#elif LAB==11
    return metric(4,"BEEP",aux,0,"HZ")&&oled_line(6,message);
#elif LAB==4
    return oled_line(4,aux?"MIST ON":"MIST OFF")&&oled_line(6,message);
#elif LAB==1
    return metric(4,"MIN",s->min,1,"CM")&&metric(6,flags?"ERR MAX":"MAX",s->max,1,"CM");
#else
    return metric(4,"MIN",s->min,decimal[LAB],unit[LAB])&&metric(6,flags?"ERR MAX":"MAX",s->max,decimal[LAB],unit[LAB]);
#endif
#endif
#endif
}
