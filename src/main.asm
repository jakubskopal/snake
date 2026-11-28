; ---------------------------------------------------------------------------
; Stage 2 - the program.  16-bit real mode.
;
; Stage 1 jumped here with the segment registers zeroed and a stack below
; 0x7C00, so every label's offset doubles as its physical address.
; ---------------------------------------------------------------------------

[bits 16]                                   ; still 16-bit real mode
[org 0x7e00]                                ; stage 1 loads us right after itself

; ---------------------------------------------------------------------------
; main - initialise hardware, then run the game loop forever.
;
; One loop iteration = one game tick:
;   move the snake -> react to what the head hit -> rebuild the board
;   matrix -> respawn fruit -> draw it -> wait ~4 timer ticks for a key.
; Hitting the snake's own body halts the machine (game over).
; ---------------------------------------------------------------------------
main:
    ; Stage 1 already set these, but stage 2 should not depend on how it was
    ; entered - it may be reached from a debugger or a different loader.
    xor ax, ax                              ; AX = 0
    mov ds, ax                              ; data segment = 0
    mov es, ax                              ; extra segment = 0
    mov ss, ax                              ; stack segment = 0
    mov sp, 0x7c00                          ; stack just below the boot sector

    call serial_init                        ; COM1 at 9600 8N1
    call vga_init                           ; switch to 320x200x256 graphics

    ; The greeting goes to the serial port only.  Mode 13h has replaced the
    ; text screen, and BIOS teletype output would draw an 8x8 glyph into the
    ; framebuffer we are about to use as a canvas.  `make test` watches COM1,
    ; so it is unaffected.
    mov si, msg_hello                       ; SI -> greeting
    call serial_puts                        ; send it to COM1

    ; CS: here
    ; DS: also here
    ; ES: video memory
    mov ax, cs                              ; AX = our code segment
    mov ds, ax                              ; data lives alongside the code
    mov ax, VGA_SEG                         ; AX = 0xA000
    mov es, ax                              ; ES:DI now addresses the framebuffer

    call random_init                        ; seed the RNG from the BIOS clock

.loop:
    call snake_step                         ; move; AX = what the head landed on
    cmp ax, 0                               ; empty cell?
    jz .no_colision                         ; yes - nothing to handle

    cmp ax, SNAKE_APPLE                     ; compare with the apple code (6)
    jl .hang                                ; 1..5 = snake head/tail -> game over
    jnz .not_apple                          ; above 6 - check for cake

    ; apple adds 1
    mov word [apple_position], -1           ; apple eaten, mark it absent
    inc [snake_lengthening_remaining]       ; grow by one segment
    jmp .no_colision                        ; continue with the frame

.not_apple:
    cmp ax, SNAKE_CAKE                      ; was it the cake (7)?
    jnz .no_colision                        ; no - unknown code, ignore

    ; cake adds 4
    mov word [cake_position], -1            ; cake eaten, mark it absent
    add [snake_lengthening_remaining], 4    ; grow by four segments

.no_colision:
    ; Rebuild the board before spawning fruit, so the spawners see the snake
    ; where it is now (not last frame) and cannot drop fruit under its head.
    call drawing_clear_matrix               ; wipe the board matrix
    call snake_to_matrix                    ; put head and tail into it
    call fruit_to_matrix                    ; existing fruit, so new fruit avoids it
    call ensure_apple                       ; spawn an apple if there is none
    call maybe_cake                         ; occasionally spawn a cake
    call fruit_to_matrix                    ; add any fruit just spawned
    call draw_board                         ; render the matrix to the screen
    call check_key_or_wait                  ; pace the game; AL = key or 0
    cmp al, 0                               ; was a key pressed?
    jz .loop                                ; no - next tick

    ; key pressed
    call snake_turn                         ; maybe change direction

    jmp .loop                               ; next tick

.hang:
    ; ----- halt -----------------------------------------------------------
    ; A lone HLT only parks the CPU until the next interrupt arrives - and in
    ; real mode the BIOS timer tick is still firing - so the interrupt flag
    ; goes down first and the jump catches anything that still wakes us.

    cli                                     ; mask interrupts
    hlt                                     ; stop the CPU
    jmp .hang                               ; re-halt if an NMI wakes us

; ---------------------------------------------------------------------------
; Data
; ---------------------------------------------------------------------------
msg_hello db "Hello, World!", 13, 10, 0     ; greeting sent to serial, CRLF + NUL

%include "lib/vga.inc"                      ; video mode setup
%include "lib/serial.inc"                   ; COM1 output
%include "lib/drawing.inc"                  ; board matrix + sprite renderer
%include "lib/snake.inc"                    ; game logic
%include "lib/kb.inc"                       ; keyboard/timing + RNG

section .bss                                ; uninitialised data, not in the image
snake_tail_positions:                       ; board index of each tail segment
                resw MATRIX_SIZE            ; one word per cell, worst case

matrix:                                     ; board: one byte (cell code) per cell
                resb MATRIX_SIZE            ; MATRIX_WIDTH * MATRIX_HEIGHT bytes
