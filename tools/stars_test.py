"""提取实际固件函数，使用 ARM GCC 与 Unicorn 在模拟输入下检查。"""
from pathlib import Path
import subprocess,tempfile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_R0,UC_ARM_REG_LR
root=Path(__file__).resolve().parents[1]/'advanced'
def src(k):return (root/k/'firmware/main.c').read_text('utf8')
keys=src('B21').split('typedef struct')[1].split('static int scan_keys')[0]
adc=src('B42').split('static void sample_adc')[1].split('static void reset')[0]
for k in ['B22','B41','B61','B62','B63']:assert adc in src(k)
harness="""
#include <stdint.h>
typedef struct"""+keys+"""
static volatile int mode,reads,converted,errors;
static int start(int a){return mode!=1;}
static int send_byte(int a){return 1;}
static void stop(void){}
static void delay(int a){}
static int recv_byte(uint8_t *x,int last){
 if(mode==2)return 0;
 if(!last)reads++;
 *x=last?131:mode==3?211:mode==4||reads<3?67:195;
 return 1;
}
static int write3(int a,int b,int c,int d){return mode!=5;}
static void print(const char *v){errors++;}
static void report(const char *n,int a,int r,int s){converted++;}
static void sample_adc"""+adc+"""
__attribute__((section(".entry"))) int check(void){
 KeyState s={0};
 for(unsigned k=0;k<16;k++){
  unsigned x=255^(k<<4);
  unsigned prev=255^s.stable;
  if(next_keys(&s,x)!=prev||next_keys(&s,x)!=prev)return 1;
  if(next_keys(&s,x)!=(255^k))return 2;
 }
 for(int i=0;i<8;i++)if(next_keys(&s,(i&1)?255:15)!=240)return 3;
 for(mode=0;mode<=5;mode++){
  reads=converted=errors=0;
  sample_adc("A0",72,195);
  if(mode==0&&(reads!=3||converted!=1||errors))return 4;
  if(mode!=0&&(converted||!errors))return 5;
  if(mode==4&&reads!=20)return 6;
 }
 return 0;
}
"""
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'test.c').write_text(harness,'utf8')
 (p/'test.ld').write_text('SECTIONS { . = 0x10000; .text : { *(.entry) *(.text*) *(.rodata*) } . = 0x20000; .bss : { *(.bss*) } }')
 subprocess.run('arm-none-eabi-gcc -std=gnu11 -Os -mthumb -mcpu=cortex-m3 -nostdlib -ffreestanding -T test.ld test.c -o test.elf'.split(),cwd=p,check=True)
 subprocess.run('arm-none-eabi-objcopy -O binary test.elf test.bin'.split(),cwd=p,check=True)
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,0x20000)
 u.mem_write(0x10000,(p/'test.bin').read_bytes());u.reg_write(UC_ARM_REG_SP,0x2fff0);u.reg_write(UC_ARM_REG_LR,0x2f001)
 u.emu_start(0x10001,0x2f000,timeout=2000000)
 from unicorn.arm_const import UC_ARM_REG_PC
 assert u.reg_read(UC_ARM_REG_PC)==0x2f000 and u.reg_read(UC_ARM_REG_R0)==0
 print('16 种按键组合、触点抖动和 6 种采样情形通过')
