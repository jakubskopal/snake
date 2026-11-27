; ---------------------------------------------------------------------------
; Stage 2 - the program.  16-bit real mode.
;
; Stage 1 jumped here with the segment registers zeroed and a stack below
; 0x7C00, so every label's offset doubles as its physical address.
; ---------------------------------------------------------------------------

[bits 16]
[org 0x7e00]

main:
    ; Stage 1 already set these, but stage 2 should not depend on how it was
    ; entered - it may be reached from a debugger or a different loader.
    xor ax, ax
    mov ds, ax
    mov es, ax
    mov ss, ax
    mov sp, 0x7c00

    call serial_init
    call vga_init

    ; The greeting goes to the serial port only.  Mode 13h has replaced the
    ; text screen, and BIOS teletype output would draw an 8x8 glyph into the
    ; framebuffer we are about to use as a canvas.  `make test` watches COM1,
    ; so it is unaffected.
    mov si, msg_hello
    call serial_puts

    ; ----- first pixel ----------------------------------------------------
    ; Straight into the framebuffer: A000:0000 is the top-left pixel, and in
    ; mode 13h one byte is one pixel.  Setting the mode blanked the screen, so
    ; this ends up the only lit pixel on it.
    mov ax, VGA_SEG
    mov es, ax
    mov byte [es:0], VGA_WHITE

    ; ----- halt -----------------------------------------------------------
    ; A lone HLT only parks the CPU until the next interrupt arrives - and in
    ; real mode the BIOS timer tick is still firing - so the interrupt flag
    ; goes down first and the jump catches anything that still wakes us.
    cli
.hang:
    hlt
    jmp .hang

; ---------------------------------------------------------------------------
; Data
; ---------------------------------------------------------------------------
msg_hello db "Hello, World!", 13, 10, 0

%include "lib/vga.inc"
%include "lib/serial.inc"
