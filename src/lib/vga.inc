; ---------------------------------------------------------------------------
; VGA mode 13h - 320x200, 256 colours, linear framebuffer.
;
; This is the mode worth having for a game.  One byte per pixel, no planes and
; no bit masks: the framebuffer at 0xA0000 is 64000 bytes laid out left to
; right, top to bottom, and a pixel is a single store.  That fits in one real-
; mode segment exactly, so a 16-bit offset addresses the whole screen and no
; segment arithmetic is needed mid-frame.
;
; Each byte is an index into the palette rather than a colour, so the default
; VGA palette decides what the numbers look like.  Of it, 0 is black and 15 is
; white; 16-31 are a grey ramp and the rest are colour ramps.
;
; This file only establishes the mode; the board renderer lives in
; drawing.inc and writes to ES:DI with ES = VGA_SEG, offset y*VGA_WIDTH + x.
; ---------------------------------------------------------------------------

VGA_SEG    equ 0xa000               ; framebuffer at 0xA0000
VGA_WIDTH  equ 320                  ; pixels (= bytes) per line
VGA_HEIGHT equ 200                  ; lines

VGA_BLACK  equ 0                    ; palette index: black
VGA_WHITE  equ 15                   ; palette index: white

; ---------------------------------------------------------------------------
; vga_init - switch to mode 13h.  Setting the mode also blanks the screen, so
; there is no separate clear to do on the way in.
;
; Note this replaces the BIOS text screen: INT 10h teletype still draws here,
; but as an 8x8 glyph rendered into the framebuffer, which is not what we want
; underneath a game.  Stage 2 talks to the serial port instead.
; ---------------------------------------------------------------------------
vga_init:
    push ax                         ; preserve AX
    mov ax, 0x0013                  ; AH=00 set video mode, AL=13h
    int 0x10                        ; BIOS video service
    pop ax                          ; restore AX
    ret                             ; done
