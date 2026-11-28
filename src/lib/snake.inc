SNAKE_DIRECTION_UP equ 1
SNAKE_DIRECTION_DOWN equ 2
SNAKE_DIRECTION_LEFT equ 3
SNAKE_DIRECTION_RIGHT equ 4
SNAKE_TAIL equ 5
SNAKE_APPLE equ 6
SNAKE_CAKE equ 7

fruit_to_matrix:
                mov bx, [apple_position]
                cmp bx, -1
                jz .apple_not_there

                mov byte [matrix + bx], SNAKE_APPLE                

.apple_not_there:
                mov bx, [cake_position]
                cmp bx, -1
                jz .cake_not_there

                mov byte [matrix + bx], SNAKE_CAKE

.cake_not_there:
                ret

snake_to_matrix:
                lea di, [matrix]

                mov al, [snake_direction]
                mov bx, [snake_head_position]
                mov [di + bx], al

                lea si, [snake_tail_positions]
                mov cx, [snake_tail_length]
                cmp cx, 0
                jz .no_tail

.next_tail_position:
                mov bx, [si]
                mov [di + bx], SNAKE_TAIL
                inc si
                inc si
                dec cx
                jnz .next_tail_position

.no_tail:
                ret

snake_step:
                ; shift the tail
                mov ax, [snake_tail_length]
                cmp ax, 0
                jz .no_tail

                lea si, [snake_tail_positions]
                mov cx, ax
                shl ax, 1
                add si, ax
                
.next_position:
                mov ax, [si - 2]
                mov [si], ax
                sub si, 2
                dec cx
                jnz .next_position
                
.no_tail:
                xor dx, dx
                lea si, [snake_direction_step_table]
                mov dl, [snake_direction]
                shl dx, 1
                add si, dx
                mov dx, [si]
                mov bx, [snake_head_position]
                mov [snake_tail_positions], bx

                mov ax, bx
                mov cl, 20
                div cl
                ; al = position / 20
                ; ah = position % 20
                cmp ah, 0 ; left border
                jnz .not_left_break
                cmp byte [snake_direction], SNAKE_DIRECTION_LEFT
                jnz .not_left_break
                add bx, MATRIX_WIDTH
                jmp .no_more_borders

.not_left_break:
                cmp ah, MATRIX_WIDTH - 1 ; right border
                jnz .not_right_break
                cmp byte [snake_direction], SNAKE_DIRECTION_RIGHT
                jnz .not_right_break
                sub bx, MATRIX_WIDTH
                jmp .no_more_borders

.not_right_break:
                cmp al, 0 ; upper border
                jnz .not_top_break
                cmp byte [snake_direction], SNAKE_DIRECTION_UP
                jnz .not_top_break                
                add bx, MATRIX_SIZE
                jmp .no_more_borders

.not_top_break:
                cmp al, MATRIX_HEIGHT - 1 ; ;lower border
                jnz .no_more_borders
                cmp byte [snake_direction], SNAKE_DIRECTION_DOWN
                jnz .no_more_borders                
                sub bx, MATRIX_SIZE

.no_more_borders:
                add bx, dx
                mov [snake_head_position], bx

                cmp [snake_lengthening_remaining], 0
                jz .no_lengthening
                inc [snake_tail_length]
                dec [snake_lengthening_remaining]

.no_lengthening:
                xor ax, ax
                mov al, [matrix + bx]
                ret

snake_turn:
                ; input: al = key pressed
                cmp al, 'a'
                jz .left
                cmp al, 'w'
                jz .up
                cmp al, 's'
                jz .down
                cmp al, 'd'
                jz .right
.ignore:
                ret

.up:
                cmp byte [snake_direction], SNAKE_DIRECTION_DOWN
                jz .ignore
                mov byte [snake_direction], SNAKE_DIRECTION_UP
                ret

.down:
                cmp byte [snake_direction], SNAKE_DIRECTION_UP
                jz .ignore
                mov byte [snake_direction], SNAKE_DIRECTION_DOWN
                ret

.left:
                cmp byte [snake_direction], SNAKE_DIRECTION_RIGHT
                jz .ignore
                mov byte [snake_direction], SNAKE_DIRECTION_LEFT
                ret

.right:
                cmp byte [snake_direction], SNAKE_DIRECTION_LEFT
                jz .ignore
                mov byte [snake_direction], SNAKE_DIRECTION_RIGHT
                ret

ensure_apple:
                cmp word [apple_position], -1
                jnz .apple_there

.already_occupied_1:
                call random
                xor dx, dx
                mov cx, MATRIX_SIZE
                div cx
                ; reminder in DX
                mov bx, dx
                cmp byte [matrix + bx], 0
                jnz .already_occupied_1

                mov word [apple_position], dx

.apple_there:
                ret 

maybe_cake:
                cmp word [cake_position], -1
                jnz .cake_there

.already_occupied_2:
                call random
                xor dx, dx
                mov cx, MATRIX_SIZE
                div cx
                ; reminder in DX
                ; divisor in AX
                cmp ax, 0
                jnz .cake_there
                mov bx, dx
                cmp byte [matrix + bx], 0
                jnz .already_occupied_2

                mov word [cake_position], dx

.cake_there:
                ret

snake_direction:
                db SNAKE_DIRECTION_RIGHT

snake_head_position:
                dw 1

snake_tail_length:
                dw 1

snake_lengthening_remaining:
                dw 10

snake_direction_step_table:
                dw 0
                dw -MATRIX_WIDTH        ; up
                dw MATRIX_WIDTH         ; down
                dw -1                   ; left
                dw 1                    ; right

apple_position:
                dw -1

cake_position:
                dw -1
