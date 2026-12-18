"""为选定功能生成上电诊断程序，复用 AF 的总线与启动代码。"""
from design import *
import shutil
def firmware(root):
 k=root.name;mods=PROFILES[k][1]
 fw=root/'firmware';fw.mkdir(exist_ok=True)
 af=REPO/'advanced/AF/firmware'
 for f in ['memory.ld','build.ps1']:shutil.copy2(af/f,fw/f)
 s=(af/'main.c').read_text('utf8')
 start=s[:s.index('static uint8_t crc')]+s[s.index('static void put'):s.index('static void number')]
 steps=[];initial=[]
 def readout(label,a,r,size=2):
  steps.append(f'report("{label}",{a},{r},{size});')
 if 'TEMP' in mods:
  for j in range(2):readout('TMP'+str(j),(76 if 'ADC' in mods else 72)+j,0)
 if 'INA' in mods:
  readout('SHUNT',64,1);readout('BUS',64,2)
 for j,tag in enumerate(['ADC','ADC2']):
  if tag in mods:
   for channel in range(4):
    steps.append(f'sample_adc("{chr(65+j)}{channel}",{72+j},{195+16*channel});')
 for j,tag in enumerate(['DAC','DAC2']):
  if tag in mods:steps.append(f'print(write2({76+j},0,0)?"DAC{j}=0 ":"DAC{j}! ");')
 if 'IO' in mods:
  initial.append('write2(32,1,255); write2(32,3,240);')
  if k=='B21':
   initial.append('KeyState keys={0};')
   steps.append('report("IO",32,0,1);')
  else:steps.append('write2(32,1,255u^(1u<<(cycle&3u))); report("IO",32,0,1);')
 if 'RS' in mods:
  initial.extend(['REG(0x4002101c)|=(3u<<17);','REG(PORTA)=(REG(PORTA)&~0xf00u)|0xa00;','REG(PORTB+4)=(REG(PORTB+4)&~0xf00u)|0xa00;','for(unsigned p=0x40004400;p<=0x40004800;p+=1024){REG(p+8)=833; REG(p+12)=0x200c;}'])
  steps.append('for(unsigned p=0x40004400;p<=0x40004800;p+=1024){if(REG(p)&128)REG(p+4)=85; delay(2000); print(((REG(p)&32)&&REG(p+4)==85)?"RS=55 ":"RS? ");}')
 if 'CAN' in mods:
  initial.append('REG(PORTA+16)=1u<<12; REG(PORTA+4)=(REG(PORTA+4)&~0xf0000u)|0x20000;')
  steps.append('print((REG(PORTA+8)&(1u<<11))?"RX=1 ":"RX=0 ");')
 start+=r"""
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
"""
 if 'ADC' in mods:start+="""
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
"""
 if k=='B21':start+="""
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
"""
 start+=s[s.index('static void reset'):s.index('delay(120000);')]+"""delay(120000);
    REG(0x40021000)|=1u<<18;
    REG(0x40021000)|=1u<<16;
    delay(20000);
    """+'\n    '.join(initial)+f"""
    for(unsigned cycle=0;;cycle++){{
        REG(PORTC+16)=(cycle&1)?(1u<<13):(1u<<29);
        print("{k} "); print(REG(0x40021000)&(1u<<17)?"HSE+ ":"HSE! ");
        """+'\n        '.join(steps)+r"""
        print("\r\n");
        delay(1000000);
    }
}
"""+s[s.index('static void fault'):]
 if k=='B21':
  start=start.replace('delay(1000000);',r"""int valid=1;
        for(unsigned i=0;i<80;i++){
            if(!scan_keys(&keys))valid=0;
            delay(10000);
        }
        if(!valid){
            print("KEY!\r\n");
            write2(32,1,255); write2(32,3,240);
        }""")
 (fw/'main.c').write_text('\n'.join(line.rstrip() for line in start.splitlines())+'\n','utf8')
if __name__=='__main__':
 for k in PROFILES:firmware(Path(sys.argv[1])/k)
