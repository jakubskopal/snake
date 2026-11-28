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

    ; CS: here
    ; DS: also here
    ; ES: video memory
    mov ax, cs
    mov ds, ax
    mov ax, VGA_SEG
    mov es, ax

    call random_init

.loop:
    call snake_step
    cmp ax, 0
    jz .no_colision

    cmp ax, SNAKE_APPLE
    jl .hang
    jnz .not_apple

    ; apple adds 1
    mov word [apple_position], -1
    inc [snake_lengthening_remaining]
    jmp .no_colision

.not_apple:
    cmp ax, SNAKE_CAKE
    jnz .no_colision

    ; cake adds 4
    mov word [cake_position], -1
    add [snake_lengthening_remaining], 4

.no_colision:
    call ensure_apple
    call maybe_cake
    call drawing_clear_matrix
    call snake_to_matrix
    call fruit_to_matrix
    call draw_board
    call check_key_or_wait
    cmp al, 0
    jz .loop

    ; key pressed
    call snake_turn

    jmp .loop

.hang:
    ; ----- halt -----------------------------------------------------------
    ; A lone HLT only parks the CPU until the next interrupt arrives - and in
    ; real mode the BIOS timer tick is still firing - so the interrupt flag
    ; goes down first and the jump catches anything that still wakes us.

    cli
    hlt
    jmp .hang

; ---------------------------------------------------------------------------
; Data
; ---------------------------------------------------------------------------
msg_hello db "Hello, World!", 13, 10, 0

%include "lib/vga.inc"
%include "lib/serial.inc"
%include "lib/drawing.inc"
%include "lib/snake.inc"
%include "lib/kb.inc"

section .bss
snake_tail_positions:
                resw MATRIX_SIZE

matrix: 
                resb MATRIX_SIZE
