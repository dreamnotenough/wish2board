"""在 Unicorn 上执行 Cortex-M3 逻辑测试与 HEX 完整性检查。"""
from build import root,run,flags
from pathlib import Path
from tempfile import TemporaryDirectory
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_R0,UC_ARM_REG_R1

for k in range(1,13):
    data={}
    for row in (root/f'L{k}.hex').read_text().splitlines():
        b=bytes.fromhex(row[1:])
        assert row.startswith(':') and len(b)==b[0]+5 and sum(b)%256==0
        if b[3]==4:base=int.from_bytes(b[4:6],'big')<<16
        if b[3]==0:
            addr=base+int.from_bytes(b[1:3],'big')
            for i,x in enumerate(b[4:-1]):
                assert 0x8000000<=addr+i<0x8010000
                data[addr+i]=x
    assert b[3]==1
    sp,pc=[int.from_bytes(bytes(data[0x8000000+i+j] for j in range(4)),'little') for i in [0,4]]
    assert sp==0x20002800 and pc&1 and pc-1 in data
print('12 个固件校验和、烧录地址、栈顶及复位入口通过')
with TemporaryDirectory() as tmp:
    p=Path(tmp)
    (p/'test.ld').write_text('SECTIONS { . = 0x10000; .text : { KEEP(*(.entry)) *(.text*) *(.rodata*) } }')
    run('arm-none-eabi-gcc',*flags,'-T',p/'test.ld','test.c','-lgcc','-o',p/'test.elf')
    run('arm-none-eabi-objcopy','-O','binary',p/'test.elf',p/'test.bin')
    for k in range(3):
        for sign in [-1,1]:
            u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
            u.mem_map(0x10000,0x20000)
            u.mem_write(0x10000,(p/'test.bin').read_bytes())
            for reg,v in [(UC_ARM_REG_LR,0x2f001),(UC_ARM_REG_SP,0x2fff0),(UC_ARM_REG_R0,k),(UC_ARM_REG_R1,sign)]:
                u.reg_write(reg,v)
            u.emu_start(0x10001,0x2f000,timeout=2000000)
            line=u.reg_read(UC_ARM_REG_R0)
            assert u.reg_read(UC_ARM_REG_PC)==0x2f000 and line==0,(k,sign,line)
            print('参数组',k+1,'称重信号极性',sign,'通过')
