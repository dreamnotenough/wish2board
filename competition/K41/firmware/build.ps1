Set-Location $PSScriptRoot
arm-none-eabi-gcc -mcpu=cortex-m3 -mthumb -ffreestanding -nostdlib -Os -Wall -Wextra -Werror -fno-unwind-tables -ffunction-sections -Wl,--gc-sections -DLAB=6 -Tmemory.ld main.c -lgcc -o board.elf
if($LASTEXITCODE){throw "编译失败"}
arm-none-eabi-objcopy -O ihex board.elf K41.hex
