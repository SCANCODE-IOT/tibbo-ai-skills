ENTRY(reset)
SECTIONS {
 . = 0x08008200;
 .vectors : { KEEP(*(.vectors)) }
 .text : { *(.text*) *(.rodata*) }
 /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) }
}
