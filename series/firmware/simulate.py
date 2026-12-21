"""执行交付的 Intel HEX。模拟总线应答、时钟计数和串口，检查首帧输出。"""
from pathlib import Path
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_MEM_WRITE,UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_SP
import struct
from collections import defaultdict

root=Path(__file__).resolve().parent
sda,scl=128,64
class Bus:
    def __init__(self,lab,online,limit=1,cmd=b''):
        self.cmd=list(cmd)
        self.limit=limit
        self.lines=[]
        self.lab=lab
        self.online=online
        self.addr=None
        self.active=False
        self.pins=sda|scl
        self.pull=0
        self.t=0
        self.frame=bytearray()
        self.uart=0x40013800
        self.pointer=defaultdict(int)
        self.regs=defaultdict(int)

    def read(self,a,r):
        if a in (72,73) and self.lab in (2,5,11,13,16):
            cfg=self.regs[a,1]*256+self.regs[a,2]
            if r==1:return [cfg>>8,cfg&255]
            channel=(cfg>>12)&3
            raw=[8000,16000,24000,20800][channel]+(a-72)*800
            if self.lab==11:raw=[13200,26400][channel]
            if self.lab==13:raw=[8002,8000][channel]
            return [raw>>8,raw&255]
        return {(72,0):[25,0],(73,0):[19,0],(64,1):[3,32],
                (64,2):[25,2],(32,0):[239]}[a,r]

    def rise(self):
        if not self.active:return
        shift=7-self.bit
        if self.bit==8:
            self.pull=sda if self.online and not self.reading else 0
            if self.addr is None:
                self.addr=self.byte>>1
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
        elif addr==0x40010c08:self.set(u,addr,self.pins&~self.pull)
        elif addr in (0x40004400,0x40004800):
            self.set(u,addr,128 | (32 if self.online and self.lab==3 else 0))
        elif addr==self.uart:
            receive=bool(self.lines and self.cmd)
            self.set(u,addr,160 if receive else 128)
            if receive:self.set(u,addr+4,self.cmd.pop(0))
        elif addr==self.uart+4:
            self.frame.append(value)
            if value==10:
                self.lines.append(self.frame.decode().strip().split(','))
                if len(self.lines)==self.limit:u.emu_stop()
                else:self.frame.clear()
        elif addr==0xe0001004:
            self.t=(self.t+4000)&0xffffffff
            self.set(u,addr,self.t)
    @staticmethod
    def set(u,addr,value):u.mem_write(addr,struct.pack('<I',value))

    def boot(self):
        u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
        for addr,size in [(0x8000000,65536),(0x20000000,0x3000),(0x40000000,0x22000),(0xe0000000,0x10000)]:
            u.mem_map(addr,size)
        for row in (root/f'S{self.lab:02}.hex').read_text().splitlines():
            b=bytes.fromhex(row[1:])
            assert len(b)==b[0]+5 and sum(b)%256==0
            if b[3]==4:base=int.from_bytes(b[4:6],'big')<<16
            if b[3]==0:
                p=base+int.from_bytes(b[1:3],'big')
                assert 0x8000000<=p<p+b[0]<=0x8008000
                u.mem_write(p,b[4:-1])
        for a in [0x40010c08,0xe0001004,self.uart,0x40004400,0x40004800]:
            u.hook_add(UC_HOOK_MEM_READ,self.hook,None,a,a)
        for a in [0x40010c10,self.uart+4]:
            u.hook_add(UC_HOOK_MEM_WRITE,self.hook,None,a,a)
        sp,pc=struct.unpack('<II',u.mem_read(0x8000000,8))
        assert sp==0x20002800 and 0x8000000<pc<0x8008000 and pc%2==1
        u.reg_write(UC_ARM_REG_SP,sp)
        u.emu_start(pc,0x8010000,timeout=3000000,count=3000000)
        assert self.frame.endswith(b'\r\n'),self.frame
        return self.frame.decode().strip().split(',')

expected={
 1:[2500,1900,600,1],2:[1000]*4+[2000]*4+[3000]*4+[2600]*4,
 3:[1,1],4:[800,3200,0],5:[1000,2000,3000,2600,12],6:[2500,1900],
 7:[0,0],8:[800,3200,256,256],9:[0,0],10:[0]*5,11:[1000,0],12:[0]*6,
 13:[800,3200,3],14:[0,0],15:[2500,1900],16:[1000,2000,3000,2600,1100,2100,3100,2700,0,6,2100],
 17:[800,3200,1],18:[0]
}
if __name__=='__main__':
    for lab in range(1,19):
        for online in (True,False):
            out=Bus(lab,online).boot()
            print('正常应答' if online else '无外设应答',','.join(out))
            assert out[0]==f'S{lab:02}'
            fields=list(map(int,out[1:]))
            if online:assert fields==[0,*expected[lab]]
            elif lab==3:assert fields==[0,0,0]
            elif lab==12:assert fields==[0]*7
            else:assert fields==[1]

    def final(lab,n,cmd=b''):
        bus=Bus(lab,True,n,cmd)
        out=bus.boot()
        print('连续帧检查',','.join(out))
        return list(map(int,out[1:]))
    assert final(7,2,b'g')==[0,0,3000]
    assert final(9,3)==[0,1,500]
    assert final(10,4)==[0,1,1,0,0,0]
    assert final(14,3)==[0,1,1]
    assert final(14,4)==[0,1,0]
    assert final(18,2,b'V1500\r')==[0,1500]
    assert final(18,2,b'V3100\r')==[0,0]
