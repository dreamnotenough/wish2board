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
    steps.append(f'if(write3({72+j},1,{195+16*channel},131)) {{ delay(12000); report("{chr(65+j)}{channel}",{72+j},0,2); }} else print("ADC! ");')
 for j,tag in enumerate(['DAC','DAC2']):
  if tag in mods:steps.append(f'print(write2({76+j},0,0)?"DAC{j}=0 ":"DAC{j}! ");')
 if 'IO' in mods:
  initial.append('write2(32,1,255); write2(32,3,240);')
  steps.append('write2(32,1,255u^(1u<<(cycle&3u))); report("IO",32,0,1);')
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
 (fw/'main.c').write_text('\n'.join(line.rstrip() for line in start.splitlines())+'\n','utf8')
if __name__=='__main__':
 for k in PROFILES:firmware(Path(sys.argv[1])/k)
