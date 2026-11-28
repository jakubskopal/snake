MATRIX_WIDTH    equ 20
MATRIX_HEIGHT   equ 20
MATRIX_SIZE     equ MATRIX_WIDTH * MATRIX_HEIGHT

SPACE           equ 1

SCREEN_REST     equ 320 - (8 + SPACE) * MATRIX_WIDTH

drawing_clear_matrix:
                xor eax, eax
                lea di, [matrix]
                mov cx, MATRIX_SIZE / 4
.loop:
                mov [di], eax
                add di, 4
                dec cx
                jnz .loop

                ret

draw_board:
                push eax
                xor edi, edi
                xor esi, esi
                xor edx, edx
                xor ecx, ecx
                xor ebx, ebx
                xor eax, eax
                lea si, [matrix]
                add di, (320/2)-(MATRIX_WIDTH*8/2)

                mov dx, MATRIX_HEIGHT

.next_matrix_line:
                push edx
                mov ax, 0

.next_screen_line:
                mov cx, 20

.next_matrix_column:
                xor bx, bx
                mov bl, [ds:si]             ; bx = symbol
                shl bx, 6                   ; bx = bx * 64  ; offset levy horni roh symbolu
                add bx, ax                  ; bx = offset levy roh spravne radky symbolu
                add bx, sprites             ; bx = adresa levy roh spravne radky symbolu
                mov edx, [bx]               ; ebx = 4 bytu symbolu
                mov [es:di], edx
                add di, 4
                add bx, 4
                mov edx, [bx]
                mov [es:di], edx
                add di, 4 + SPACE           ; screen_offset[di] += 8
                inc si                      ; matrix_offset ++

                dec cx
                jnz .next_matrix_column

                add di, SCREEN_REST         ; screen_offset[di] += SCREEN_REST
                sub si, 20                  ; matrix_offset -= 20
                add ax, 8
                cmp ax, 8 * 8
                jnz .next_screen_line

                add di, 320 * SPACE
                add si, 20
                pop edx
                dec dx
                jnz .next_matrix_line

                pop eax
                ret


sprites:        ; 0 = IGNORED
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h
                db 00h, 00h, 00h, 00h, 00h, 00h, 00h, 00h

                ; 1 = SNAKE_DIRECTION_UP
                db 00h, 00h, 00h, 04h, 04h, 00h, 00h, 00h
                db 00h, 00h, 02h, 02h, 02h, 02h, 00h, 00h
                db 00h, 02h, 02h, 02h, 02h, 02h, 02h, 00h
                db 02h, 02h, 00h, 02h, 02h, 00h, 02h, 02h
                db 02h, 02h, 0Fh, 02h, 02h, 0Fh, 02h, 02h
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h

                ; 2 = SNAKE_DIRECTION_DOWN
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 02h
                db 02h, 02h, 0Fh, 02h, 02h, 0Fh, 02h, 02h
                db 02h, 02h, 00h, 02h, 02h, 00h, 02h, 02h
                db 00h, 02h, 02h, 02h, 02h, 02h, 02h, 00h
                db 00h, 00h, 02h, 02h, 02h, 02h, 00h, 00h
                db 00h, 00h, 00h, 04h, 04h, 00h, 00h, 00h

                ; 3 = SNAKE_DIRECTION_LEFT
                db 00h, 00h, 00h, 02h, 02h, 02h, 02h, 02h
                db 00h, 00h, 02h, 02h, 02h, 02h, 02h, 02h
                db 00h, 02h, 02h, 00h, 0Fh, 02h, 02h, 02h
                db 04h, 02h, 02h, 02h, 02h, 02h, 02h, 02h
                db 04h, 02h, 02h, 02h, 02h, 02h, 02h, 02h
                db 00h, 02h, 02h, 00h, 0Fh, 02h, 02h, 02h
                db 00h, 00h, 02h, 02h, 02h, 02h, 02h, 02h
                db 00h, 00h, 00h, 02h, 02h, 02h, 02h, 02h

                ; 4 = SNAKE_DIRECTION_RIGHT
                db 02h, 02h, 02h, 02h, 02h, 00h, 00h, 00h
                db 02h, 02h, 02h, 02h, 02h, 02h, 00h, 00h
                db 02h, 02h, 02h, 0Fh, 00h, 02h, 02h, 00h
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 04h
                db 02h, 02h, 02h, 02h, 02h, 02h, 02h, 04h
                db 02h, 02h, 02h, 0Fh, 00h, 02h, 02h, 00h
                db 02h, 02h, 02h, 02h, 02h, 02h, 00h, 00h
                db 02h, 02h, 02h, 02h, 02h, 00h, 00h, 00h

                ; 5 = SNAKE_TAIL
                db 02h, 02h, 02h, 0Ah, 0Ah, 02h, 02h, 02h
                db 02h, 02h, 0Ah, 02h, 02h, 0Ah, 02h, 02h
                db 02h, 0Ah, 02h, 02h, 02h, 02h, 0Ah, 02h
                db 0Ah, 02h, 02h, 02h, 02h, 02h, 02h, 0Ah
                db 0Ah, 02h, 02h, 02h, 02h, 02h, 02h, 0Ah
                db 02h, 0Ah, 02h, 02h, 02h, 02h, 0Ah, 02h
                db 02h, 02h, 0Ah, 02h, 02h, 0Ah, 02h, 02h
                db 02h, 02h, 02h, 0Ah, 0Ah, 02h, 02h, 02h

                ; 6 = APPLE
                db 00h, 00h, 00h, 00h, 06h, 02h, 02h, 00h
                db 00h, 04h, 04h, 00h, 06h, 04h, 04h, 00h
                db 04h, 0Ch, 04h, 04h, 04h, 04h, 04h, 04h
                db 04h, 0Ch, 04h, 04h, 04h, 04h, 04h, 04h
                db 04h, 04h, 04h, 04h, 04h, 04h, 04h, 04h
                db 04h, 04h, 04h, 04h, 04h, 04h, 04h, 04h
                db 00h, 04h, 04h, 04h, 04h, 04h, 04h, 00h
                db 00h, 00h, 04h, 04h, 04h, 04h, 00h, 00h                

                ; 7 = CAKE
                db 00h, 00h, 00h, 0Eh, 00h, 00h, 00h, 00h
                db 00h, 00h, 00h, 0Dh, 00h, 00h, 00h, 00h
                db 00h, 0Fh, 0Fh, 0Fh, 0Fh, 0Fh, 0Fh, 00h
                db 0Fh, 0Fh, 0Ch, 0Fh, 0Fh, 0Ch, 0Fh, 0Fh
                db 06h, 0Fh, 06h, 06h, 0Fh, 06h, 06h, 0Fh
                db 06h, 06h, 06h, 06h, 06h, 06h, 06h, 06h
                db 0Dh, 0Dh, 0Dh, 0Dh, 0Dh, 0Dh, 0Dh, 0Dh
                db 06h, 06h, 06h, 06h, 06h, 06h, 06h, 06h