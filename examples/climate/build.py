"""使用 ARM GNU 工具链生成 L4 温湿度演示固件，原 L4.hex 不受影响。"""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin", type=Path, help="ARM GNU 工具链的 bin 目录")
    options = parser.parse_args()

    def tool(name):
        folder = str(options.bin.resolve()) if options.bin else None
        exe = shutil.which("arm-none-eabi-" + name, path=folder)
        if not exe:
            parser.error(f"找不到 arm-none-eabi-{name}，请设置 PATH 或指定 --bin")
        return exe

    with tempfile.TemporaryDirectory() as tmp:
        elf, hexfile = Path(tmp) / "climate.elf", Path(tmp) / "climate.hex"
        subprocess.run([
            tool("gcc"), "-mcpu=cortex-m3", "-mthumb", "-ffreestanding", "-nostdlib",
            "-Os", "-Wall", "-Wextra", "-Werror", "-fno-unwind-tables",
            "-ffunction-sections", "-Wl,--gc-sections", "-Wl,--build-id=none",
            "-T../../integrated/firmware/memory.ld", "main.c", "-lgcc", "-o", elf,
        ], cwd=HERE, check=True)
        subprocess.run([tool("objcopy"), "-O", "ihex", elf, hexfile], check=True)
        output = HERE / "climate.hex"
        output.write_bytes(hexfile.read_bytes().replace(b"\r\n", b"\n"))
        print("固件生成成功", output.name, output.stat().st_size, "字节")


if __name__ == "__main__":
    main()
