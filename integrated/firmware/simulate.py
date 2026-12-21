"""执行交付的 Intel HEX。模拟总线应答、时钟计数和串口，检查首帧输出。"""
from pathlib import Path
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_MEM_WRITE,UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_SP
import struct
from collections import defaultdict

root=Path(__file__).resolve().parent
sda,scl=128,64
class Bus:
    def __init__(self,lab,online):
        self.lab=lab
        self.online=online
        self.addr=None
        self.active=False
        self.pins=sda|scl
        self.pull=0
        self.t=0
        self.oled=0
        self.frame=bytearray()
        self.uart=0x40004400 if lab==11 else 0x40013800
        self.pointer=defaultdict(int)
        self.regs=defaultdict(int)

    def read(self,a,r):
        if a==0x48 and self.lab in (1,2,12):
            cfg=self.regs[a,1]*256+self.regs[a,2]
            if r==1:return [cfg>>8,cfg&255]
            channel=(cfg>>12)&3
            x={1:[7200,0],2:[13200,26400],12:[14560,0]}[self.lab][channel]
            return [x>>8,x&255]
        sensors={
          (0x48,0):[25,0],(0x4c,0):[25,0],(0x4b,15):[1,23],(0x4b,0):[12,128],
          (0x44,0x24):[190,239,146,190,239,146],
          (0x20,0):[223],(0x4f,0):[0,64],(0x23,0x20):[2,88],
          (0x68,0):[0,0,18,2,24,18,38],(0x68,15):[0],
          (0x2a,0):[46],(0x2a,2):[0],(0x2a,0x1b):[0],(0x2a,0x12):[1,2,3],
          (0x60,4):[0],(0x60,0):[1,144],(0x50,0):[255]*4,
          (0x70,2):[0,70]
        }
        if a==0x21:return [255]
        return sensors[a,r]

    def rise(self):
        if not self.active:return
        shift=7-self.bit
        if self.bit==8:
            self.pull=sda if self.online and not self.reading else 0
            if self.addr is None:
                self.addr=self.byte>>1
                if self.addr==0x3c:self.oled+=1
                self.reading=bool(self.byte&1)
                if self.reading:self.data=self.read(self.addr,self.pointer[self.addr])
            elif not self.reading:
                if self.i==0:self.pointer[self.addr]=self.byte
                else:self.regs[self.addr,self.pointer[self.addr]+self.i-1]=self.byte
                self.i+=1
            else:self.i+=1
            self.bit=self.byte=0
            return
        if self.reading:
            self.pull=0 if self.i>=len(self.data) or self.data[self.i]&(1<<shift) else sda
        elif self.pins&sda:self.byte|=1<<shift
        self.bit+=1

    def hook(self,u,kind,addr,size,value,_):
        if addr==0x40010c10:
            old=self.pins
            self.pins=(old|value&255)&~(value>>16)
            if self.pins&scl:
                if not old&scl:self.rise()
                elif (self.pins^old)&sda:
                    self.active=not self.pins&sda
                    self.addr=None;self.reading=False
                    self.i=self.byte=self.bit=0
            else:self.pull=0
        elif addr==0x40010c08:self.set(u,addr,self.pins&~self.pull&~2)
        elif addr==self.uart:self.set(u,addr,128)
        elif addr==self.uart+4:
            self.frame.append(value)
            if value==10:u.emu_stop()
        elif addr==0xe0001004:
            self.t=(self.t+80000)&0xffffffff
            self.set(u,addr,self.t)
    @staticmethod
    def set(u,addr,value):u.mem_write(addr,struct.pack('<I',value))

    def boot(self):
        u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
        for addr,size in [(0x8000000,65536),(0x20000000,0x3000),(0x40000000,0x22000),(0xe0000000,0x10000)]:
            u.mem_map(addr,size)
        for row in (root/f'L{self.lab}.hex').read_text().splitlines():
            b=bytes.fromhex(row[1:])
            if b[3]==4:base=int.from_bytes(b[4:6],'big')<<16
            if b[3]==0:u.mem_write(base+int.from_bytes(b[1:3],'big'),b[4:-1])
        for a in [0x40010c08,0xe0001004,self.uart]:
            u.hook_add(UC_HOOK_MEM_READ,self.hook,None,a,a)
        for a in [0x40010c10,self.uart+4]:
            u.hook_add(UC_HOOK_MEM_WRITE,self.hook,None,a,a)
        sp,pc=struct.unpack('<II',u.mem_read(0x8000000,8))
        u.reg_write(UC_ARM_REG_SP,sp)
        u.emu_start(pc,0x8010000,timeout=3000000,count=3000000)
        assert self.oled>0
        assert self.frame.endswith(b'\r\n'),self.frame
        return self.frame.decode().strip().split(',')

expected=[None,200,1000,250,746,165,500,0,500,250,0,70,400]
for lab in range(1,13):
    for online in (True,False):
        out=Bus(lab,online).boot()
        print('正常应答' if online else '断开总线',','.join(out))
        assert len(out)==8 and out[0]==f'L{lab}' and out[1]=='1'
        flags=int(out[6])
        if online:
            assert int(out[2])==expected[lab] and flags=={7:16,11:1}.get(lab,0)
        else:assert flags&4 and flags&8
