; ---------------------------------------------------------------------------
; Board matrix and sprite renderer.
;
; `matrix` holds one cell code per board cell; draw_board turns each code into
; an 8x8 sprite in the mode-13h framebuffer, with a SPACE-pixel gap between
; cells.  Expects DS = data, ES = VGA_SEG.
; ---------------------------------------------------------------------------

MATRIX_WIDTH    equ 20                          ; board width in cells
MATRIX_HEIGHT   equ 20                          ; board height in cells
MATRIX_SIZE     equ MATRIX_WIDTH * MATRIX_HEIGHT ; total cells (400)

SPACE           equ 1                           ; gap between cells, pixels

SCREEN_REST     equ 320 - (8 + SPACE) * MATRIX_WIDTH ; bytes from end of a board line to start of the next
BOARD_PIXEL_WIDTH equ (8 + SPACE) * MATRIX_WIDTH - SPACE ; drawn width: cells + gaps between them (no trailing gap)

; ---------------------------------------------------------------------------
; drawing_clear_matrix - zero every cell of `matrix`, four bytes at a time.
; Clobbers EAX, CX, DI.
; ---------------------------------------------------------------------------
drawing_clear_matrix:
                xor eax, eax                    ; EAX = 0, the fill value
                lea di, [matrix]                ; DI -> board
                mov cx, MATRIX_SIZE / 4         ; number of dwords to clear
.loop:
                mov [di], eax                   ; clear four cells
                add di, 4                       ; next four
                dec cx                          ; one dword fewer
                jnz .loop                       ; until the board is clear

                ret                             ; done

; ---------------------------------------------------------------------------
; draw_board - render `matrix` to the screen, top-centred.
;
; For each board row, the eight pixel lines are drawn one at a time: each line
; walks all 20 cells and copies the matching 8-byte row of each cell's sprite
; (two dword moves), then the matrix pointer is rewound to redraw the same
; row's next pixel line.  Preserves EAX; clobbers EBX, ECX, EDX, ESI, EDI.
; ---------------------------------------------------------------------------
draw_board:
                push eax                        ; preserve EAX for the caller
                xor edi, edi                    ; clear full 32-bit registers so
                xor esi, esi                    ; no stale upper halves leak into
                xor edx, edx                    ; the 16-bit address arithmetic
                xor ecx, ecx                    ; ECX = 0
                xor ebx, ebx                    ; EBX = 0
                xor eax, eax                    ; EAX = 0
                lea si, [matrix]                ; SI -> first cell of the board
                add di, (320 - BOARD_PIXEL_WIDTH) / 2 ; DI -> centred x on line 0

                mov dx, MATRIX_HEIGHT           ; DX = board rows left to draw

.next_matrix_line:
                push edx                        ; save row counter (EDX reused below)
                mov ax, 0                       ; AX = byte offset of sprite row (0, 8, ..., 56)

.next_screen_line:
                mov cx, 20                      ; CX = cells per board row

.next_matrix_column:
                xor bx, bx                      ; BX = 0
                mov bl, [ds:si]             ; bx = symbol
                shl bx, 6                   ; bx = bx * 64  ; offset of the symbol's top-left corner
                add bx, ax                  ; bx = offset of the correct row of the symbol
                add bx, sprites             ; bx = address of the correct row of the symbol
                mov edx, [bx]               ; edx = first 4 pixels of that row
                mov [es:di], edx            ; blit them
                add di, 4                   ; screen offset += 4
                add bx, 4                   ; sprite offset += 4
                mov edx, [bx]               ; edx = last 4 pixels of that row
                mov [es:di], edx            ; blit them
                add di, 4 + SPACE           ; screen_offset[di] += 4 + gap
                inc si                      ; matrix_offset ++

                dec cx                      ; one cell fewer on this line
                jnz .next_matrix_column     ; until the line is complete

                add di, SCREEN_REST         ; screen_offset[di] += SCREEN_REST (next pixel line)
                sub si, 20                  ; matrix_offset -= 20 (same board row again)
                add ax, 8                   ; next sprite row
                cmp ax, 8 * 8               ; all 8 rows drawn?
                jnz .next_screen_line       ; no - draw the next pixel line

                add di, 320 * SPACE         ; skip the gap line(s) below the row
                add si, 20                  ; matrix_offset += 20 (next board row)
                pop edx                     ; restore row counter
                dec dx                      ; one board row fewer
                jnz .next_matrix_line       ; until every row is drawn

                pop eax                     ; restore caller's EAX
                ret                         ; done


; ---------------------------------------------------------------------------
; Sprites: one 8x8 block (64 bytes) per cell code, one byte per pixel, each
; byte a default-VGA-palette index:
;   00 black   02 green   04 red   06 brown   0A light green
;   0C light red   0D pink   0E yellow   0F white
; ---------------------------------------------------------------------------
sprites:        ; 0 = IGNORED (empty cell)
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h  ; row 0: empty
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h  ; row 1: empty
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h  ; row 2: empty
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h  ; row 3: empty
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h  ; row 4: empty
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h  ; row 5: empty
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h  ; row 6: empty
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h  ; row 7: empty

                ; 1 = SNAKE_DIRECTION_UP
                db 00h, 00h, 00h, 04h, 04h, 00h, 00h, 00h  ; row 0: tongue
                db 00h, 00h, 02h, 02h, 02h, 02h, 00h, 00h  ; row 1: head tip
                db 00h, 02h, 02h, 02h, 02h, 02h, 02h, 00h  ; row 2: head
                db 02h, 02h, 00h, 02h, 02h, 00h, 02h, 02h  ; row 3: pupils
                db 02h, 02h, 0Fh, 02h, 02h, 0Fh, 02h, 02h  ; row 4: eye whites
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h  ; row 5: neck
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h  ; row 6: neck
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h  ; row 7: neck

                ; 2 = SNAKE_DIRECTION_DOWN
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h  ; row 0: neck
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h  ; row 1: neck
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h  ; row 2: neck
                db 02h, 02h, 0Fh, 02h, 02h, 0Fh, 02h, 02h  ; row 3: eye whites
                db 02h, 02h, 00h, 02h, 02h, 00h, 02h, 02h  ; row 4: pupils
                db 00h, 02h, 02h, 02h, 02h, 02h, 02h, 00h  ; row 5: head
                db 00h, 00h, 02h, 02h, 02h, 02h, 00h, 00h  ; row 6: head tip
                db 00h, 00h, 00h, 04h, 04h, 00h, 00h, 00h  ; row 7: tongue

                ; 3 = SNAKE_DIRECTION_LEFT
                db 00h, 00h, 00h, 02h, 02h, 02h, 02h, 02h  ; row 0: head / neck
                db 00h, 00h, 02h, 02h, 02h, 02h, 02h, 02h  ; row 1: head / neck
                db 00h, 02h, 02h, 00h, 0Fh, 02h, 02h, 02h  ; row 2: eye
                db 04h, 02h, 02h, 02h, 02h, 02h, 02h, 02h  ; row 3: tongue + head
                db 04h, 02h, 02h, 02h, 02h, 02h, 02h, 02h  ; row 4: tongue + head
                db 00h, 02h, 02h, 00h, 0Fh, 02h, 02h, 02h  ; row 5: eye
                db 00h, 00h, 02h, 02h, 02h, 02h, 02h, 02h  ; row 6: head / neck
                db 00h, 00h, 00h, 02h, 02h, 02h, 02h, 02h  ; row 7: head / neck

                ; 4 = SNAKE_DIRECTION_RIGHT
                db 02h, 02h, 02h, 02h, 02h, 00h, 00h, 00h  ; row 0: neck / head
                db 02h, 02h, 02h, 02h, 02h, 02h, 00h, 00h  ; row 1: neck / head
                db 02h, 02h, 02h, 0Fh, 00h, 02h, 02h, 00h  ; row 2: eye
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 04h  ; row 3: head + tongue
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 04h  ; row 4: head + tongue
                db 02h, 02h, 02h, 0Fh, 00h, 02h, 02h, 00h  ; row 5: eye
                db 02h, 02h, 02h, 02h, 02h, 02h, 00h, 00h  ; row 6: neck / head
                db 02h, 02h, 02h, 02h, 02h, 00h, 00h, 00h  ; row 7: neck / head

                ; 5 = SNAKE_TAIL
                db 02h, 02h, 02h, 0Ah, 0Ah, 02h, 02h, 02h  ; row 0: diamond pattern
                db 02h, 02h, 0Ah, 02h, 02h, 0Ah, 02h, 02h  ; row 1: diamond pattern
                db 02h, 0Ah, 02h, 02h, 02h, 02h, 0Ah, 02h  ; row 2: diamond pattern
                db 0Ah, 02h, 02h, 02h, 02h, 02h, 02h, 0Ah  ; row 3: diamond pattern
                db 0Ah, 02h, 02h, 02h, 02h, 02h, 02h, 0Ah  ; row 4: diamond pattern
                db 02h, 0Ah, 02h, 02h, 02h, 02h, 0Ah, 02h  ; row 5: diamond pattern
                db 02h, 02h, 0Ah, 02h, 02h, 0Ah, 02h, 02h  ; row 6: diamond pattern
                db 02h, 02h, 02h, 0Ah, 0Ah, 02h, 02h, 02h  ; row 7: diamond pattern

                ; 6 = APPLE
                db 00h, 00h, 00h, 00h, 06h, 02h, 02h, 00h  ; row 0: stem + leaf
                db 00h, 04h, 04h, 00h, 06h, 04h, 04h, 00h  ; row 1: leaves + top
                db 04h, 0Ch, 04h, 04h, 04h, 04h, 04h, 04h  ; row 2: highlight
                db 04h, 0Ch, 04h, 04h, 04h, 04h, 04h, 04h  ; row 3: highlight
                db 04h, 04h, 04h, 04h, 04h, 04h, 04h, 04h  ; row 4: body
                db 04h, 04h, 04h, 04h, 04h, 04h, 04h, 04h  ; row 5: body
                db 00h, 04h, 04h, 04h, 04h, 04h, 04h, 00h  ; row 6: body
                db 00h, 00h, 04h, 04h, 04h, 04h, 00h, 00h  ; row 7: bottom

                ; 7 = CAKE
                db 00h, 00h, 00h, 0Eh, 00h, 00h, 00h, 00h  ; row 0: candle flame
                db 00h, 00h, 00h, 0Dh, 00h, 00h, 00h, 00h  ; row 1: candle
                db 00h, 0Fh, 0Fh, 0Fh, 0Fh, 0Fh, 0Fh, 00h  ; row 2: icing top
                db 0Fh, 0Fh, 0Ch, 0Fh, 0Fh, 0Ch, 0Fh, 0Fh  ; row 3: icing + cherries
                db 06h, 0Fh, 06h, 06h, 0Fh, 06h, 06h, 0Fh  ; row 4: icing drips
                db 06h, 06h, 06h, 06h, 06h, 06h, 06h, 06h  ; row 5: sponge
                db 0Dh, 0Dh, 0Dh, 0Dh, 0Dh, 0Dh, 0Dh, 0Dh  ; row 6: jam layer
                db 06h, 06h, 06h, 06h, 06h, 06h, 06h, 06h  ; row 7: sponge
