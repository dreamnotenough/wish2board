MEMORY {
 FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 32K
 RAM (rw) : ORIGIN = 0x20000000, LENGTH = 10K
}
SECTIONS {
 .text : { KEEP(*(.vectors)) *(.text*) *(.rodata*) } >FLASH
 .data : { *(.data*) } >RAM
 .bss : { *(.bss*) *(COMMON) } >RAM
 ASSERT(SIZEOF(.data) == 0 && SIZEOF(.bss) == 0, "需要初始化段")
}
