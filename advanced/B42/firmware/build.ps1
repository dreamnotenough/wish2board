$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    arm-none-eabi-gcc -std=gnu11 -mcpu=cortex-m3 -mthumb -ffreestanding -nostdlib -Wall -Wextra -Werror -Os -T memory.ld main.c -o terminal.elf
    if ($LASTEXITCODE) {throw '编译失败'}
    arm-none-eabi-objcopy -O ihex terminal.elf terminal.hex
    if ($LASTEXITCODE) {throw '转换失败'}
    arm-none-eabi-size terminal.elf
} finally {Pop-Location}
