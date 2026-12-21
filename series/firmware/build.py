"""从任意目录运行 python build.py，需 ARM GNU 工具链在 PATH 中。"""
from pathlib import Path
import subprocess, tempfile
root=Path(__file__).resolve().parent
flags='-mcpu=cortex-m3 -mthumb -ffreestanding -nostdlib -Os -Wall -Wextra -Werror -fno-unwind-tables -ffunction-sections -Wl,--gc-sections'.split()
def run(*args):
    subprocess.run(args,cwd=root,check=True)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        elf=Path(tmp)/'main.elf'
        for i in range(1,19):
            run('arm-none-eabi-gcc',*flags,f'-DLAB={i}','-Tmemory.ld','main.c','-lgcc','-o',elf)
            run('arm-none-eabi-objcopy','-O','ihex',elf,Path(tmp)/'main.hex')
            dst=root/f'S{i:02}.hex'
            dst.write_bytes((Path(tmp)/'main.hex').read_bytes().replace(b'\r\n',b'\n'))
            print(dst.name,dst.stat().st_size)
