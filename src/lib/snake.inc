; ---------------------------------------------------------------------------
; Snake game logic.
;
; The board is MATRIX_WIDTH x MATRIX_HEIGHT cells addressed by a single linear
; index (row * MATRIX_WIDTH + column).  The edges wrap around.  Each cell of
; `matrix` holds one of the codes below, which double as sprite numbers.
; ---------------------------------------------------------------------------

SNAKE_DIRECTION_UP equ 1                        ; head facing up
SNAKE_DIRECTION_DOWN equ 2                      ; head facing down
SNAKE_DIRECTION_LEFT equ 3                      ; head facing left
SNAKE_DIRECTION_RIGHT equ 4                     ; head facing right
SNAKE_TAIL equ 5                                ; body segment
SNAKE_APPLE equ 6                               ; apple: +1 length
SNAKE_CAKE equ 7                                ; cake: +4 length

; ---------------------------------------------------------------------------
; fruit_to_matrix - write the apple and cake (if present) into `matrix`.
; A position of -1 means "not on the board".  Clobbers BX.
; ---------------------------------------------------------------------------
fruit_to_matrix:
                mov bx, [apple_position]        ; BX = apple cell index
                cmp bx, -1                      ; no apple?
                jz .apple_not_there             ; then skip it

                mov byte [matrix + bx], SNAKE_APPLE ; mark the apple cell

.apple_not_there:
                mov bx, [cake_position]         ; BX = cake cell index
                cmp bx, -1                      ; no cake?
                jz .cake_not_there              ; then skip it

                mov byte [matrix + bx], SNAKE_CAKE ; mark the cake cell

.cake_not_there:
                ret                             ; done

; ---------------------------------------------------------------------------
; snake_to_matrix - write the snake into `matrix`: the head cell gets the
; current direction (so the right head sprite is drawn), every tail cell gets
; SNAKE_TAIL.  Clobbers AL, BX, CX, SI, DI.
; ---------------------------------------------------------------------------
snake_to_matrix:
                lea di, [matrix]                ; DI -> board

                mov al, [snake_direction]       ; AL = head code (1..4)
                mov bx, [snake_head_position]   ; BX = head cell index
                mov [di + bx], al               ; draw the head

                lea si, [snake_tail_positions]  ; SI -> tail position array
                mov cx, [snake_tail_length]     ; CX = number of tail segments
                cmp cx, 0                       ; no tail?
                jz .no_tail                     ; then we are done

.next_tail_position:
                mov bx, [si]                    ; BX = this segment's cell
                mov [di + bx], SNAKE_TAIL       ; mark it as tail
                inc si                          ; advance SI by one word...
                inc si                          ; ...(two bytes)
                dec cx                          ; one segment fewer to go
                jnz .next_tail_position         ; loop until all drawn

.no_tail:
                ret                             ; done

; ---------------------------------------------------------------------------
; snake_step - advance the snake one cell in its current direction.
;
; The tail array is shifted back by one slot and the old head position becomes
; tail[0]; the head then moves, wrapping around the board edges.  A pending
; lengthening grows the tail by one.  `matrix` still holds the previous frame,
; so looking up the new head cell tells us what was hit.
; Out: AX = code of the cell the head moved into (0 = empty).
; Clobbers BX, CX, DX, SI.
; ---------------------------------------------------------------------------
snake_step:
                ; shift the tail
                mov ax, [snake_tail_length]     ; AX = tail length
                cmp ax, 0                       ; no tail?
                jz .no_tail                     ; nothing to shift

                lea si, [snake_tail_positions]  ; SI -> tail[0]
                mov cx, ax                      ; CX = segments to move
                shl ax, 1                       ; AX = length in bytes (words)
                add si, ax                      ; SI -> tail[length] (one past end)

.next_position:
                mov ax, [si - 2]                ; AX = previous segment
                mov [si], ax                    ; copy it one slot back
                sub si, 2                       ; step towards tail[0]
                dec cx                          ; one fewer to move
                jnz .next_position              ; until tail[0] is copied to tail[1]

.no_tail:
                xor dx, dx                      ; DX = 0 (DH must be clear)
                lea si, [snake_direction_step_table] ; SI -> step table
                mov dl, [snake_direction]       ; DX = direction (1..4)
                shl dx, 1                       ; word index into the table
                add si, dx                      ; SI -> entry for this direction
                mov dx, [si]                    ; DX = index delta for one step
                mov bx, [snake_head_position]   ; BX = current head cell
                mov [snake_tail_positions], bx  ; old head becomes tail[0]

                mov ax, bx                      ; AX = head index (dividend)
                mov cl, 20                      ; divisor = board width
                div cl                          ; AX / CL
                ; al = position / 20
                ; ah = position % 20
                cmp ah, 0                       ; left border: leftmost column?
                jnz .not_left_break             ; no - try next edge
                cmp byte [snake_direction], SNAKE_DIRECTION_LEFT ; heading left?
                jnz .not_left_break             ; no - no wrap here
                add bx, MATRIX_WIDTH            ; pre-add a row so -1 lands on the right edge
                jmp .no_more_borders            ; wrap handled

.not_left_break:
                cmp ah, MATRIX_WIDTH - 1        ; right border: rightmost column?
                jnz .not_right_break            ; no - try next edge
                cmp byte [snake_direction], SNAKE_DIRECTION_RIGHT ; heading right?
                jnz .not_right_break            ; no - no wrap here
                sub bx, MATRIX_WIDTH            ; pre-subtract a row so +1 lands on the left edge
                jmp .no_more_borders            ; wrap handled

.not_right_break:
                cmp al, 0                       ; upper border: top row?
                jnz .not_top_break              ; no - try next edge
                cmp byte [snake_direction], SNAKE_DIRECTION_UP ; heading up?
                jnz .not_top_break              ; no - no wrap here
                add bx, MATRIX_SIZE             ; pre-add the board so -WIDTH lands on the bottom row
                jmp .no_more_borders            ; wrap handled

.not_top_break:
                cmp al, MATRIX_HEIGHT - 1       ; lower border: bottom row?
                jnz .no_more_borders            ; no - no wrap at all
                cmp byte [snake_direction], SNAKE_DIRECTION_DOWN ; heading down?
                jnz .no_more_borders            ; no - no wrap here
                sub bx, MATRIX_SIZE             ; pre-subtract the board so +WIDTH lands on the top row

.no_more_borders:
                add bx, dx                      ; apply the step
                mov [snake_head_position], bx   ; store the new head cell

                cmp [snake_lengthening_remaining], 0 ; still growing?
                jz .no_lengthening              ; no - length stays
                inc [snake_tail_length]         ; keep the extra shifted segment
                dec [snake_lengthening_remaining] ; one growth step used

.no_lengthening:
                xor ax, ax                      ; AX = 0 (AH must be clear)
                mov al, [matrix + bx]           ; AL = what was at the new head cell
                ret                             ; return it in AX

; ---------------------------------------------------------------------------
; snake_turn - change direction from a WASD key.  Reversing straight into
; the body is refused; any other key is ignored.
; In: AL = ASCII of the key pressed.
; ---------------------------------------------------------------------------
snake_turn:
                ; input: al = key pressed
                cmp al, 'a'                     ; 'a' = left
                jz .left                        ; matched - handle it
                cmp al, 'w'                     ; 'w' = up
                jz .up                          ; matched - handle it
                cmp al, 's'                     ; 's' = down
                jz .down                        ; matched - handle it
                cmp al, 'd'                     ; 'd' = right
                jz .right                       ; matched - handle it
.ignore:
                ret                             ; not a direction key / illegal turn

.up:
                cmp byte [snake_direction], SNAKE_DIRECTION_DOWN ; moving down?
                jz .ignore                      ; can't reverse
                mov byte [snake_direction], SNAKE_DIRECTION_UP ; turn up
                ret                             ; turn applied

.down:
                cmp byte [snake_direction], SNAKE_DIRECTION_UP ; moving up?
                jz .ignore                      ; can't reverse
                mov byte [snake_direction], SNAKE_DIRECTION_DOWN ; turn down
                ret                             ; turn applied

.left:
                cmp byte [snake_direction], SNAKE_DIRECTION_RIGHT ; moving right?
                jz .ignore                      ; can't reverse
                mov byte [snake_direction], SNAKE_DIRECTION_LEFT ; turn left
                ret                             ; turn applied

.right:
                cmp byte [snake_direction], SNAKE_DIRECTION_LEFT ; moving left?
                jz .ignore                      ; can't reverse
                mov byte [snake_direction], SNAKE_DIRECTION_RIGHT ; turn right
                ret                             ; turn applied

; ---------------------------------------------------------------------------
; ensure_apple - if there is no apple, place one on a random empty cell
; (empty in `matrix`, which main rebuilds for this frame first).
; Clobbers AX, BX, CX, DX.
; ---------------------------------------------------------------------------
ensure_apple:
                cmp word [apple_position], -1   ; is there an apple already?
                jnz .apple_there                ; yes - nothing to do

.already_occupied_1:
                call random                     ; AX = 0..32767
                xor dx, dx                      ; DX:AX = random number
                mov cx, MATRIX_SIZE             ; divisor = number of cells
                div cx                          ; DX = random % MATRIX_SIZE
                ; remainder in DX
                mov bx, dx                      ; BX = candidate cell
                cmp byte [matrix + bx], 0       ; is it free?
                jnz .already_occupied_1         ; no - pick again

                mov word [apple_position], dx   ; place the apple there

.apple_there:
                ret                             ; done

; ---------------------------------------------------------------------------
; maybe_cake - if there is no cake, spawn one with a small chance per tick:
; only when random / MATRIX_SIZE == 0 (about 400 / 32768 = 1.2 %), on the
; cell random % MATRIX_SIZE, and only if that cell is empty.
; Clobbers AX, BX, CX, DX.
; ---------------------------------------------------------------------------
maybe_cake:
                cmp word [cake_position], -1    ; is there a cake already?
                jnz .cake_there                 ; yes - nothing to do

.already_occupied_2:
                call random                     ; AX = 0..32767
                xor dx, dx                      ; DX:AX = random number
                mov cx, MATRIX_SIZE             ; divisor = number of cells
                div cx                          ; AX = quotient, DX = remainder
                ; remainder in DX
                ; quotient in AX
                cmp ax, 0                       ; the rare "spawn" case?
                jnz .cake_there                 ; no - no cake this tick
                mov bx, dx                      ; BX = candidate cell
                cmp byte [matrix + bx], 0       ; is it free?
                jnz .already_occupied_2         ; no - roll again

                mov word [cake_position], dx    ; place the cake there

.cake_there:
                ret                             ; done

; ---------------------------------------------------------------------------
; Game state
; ---------------------------------------------------------------------------
snake_direction:                                ; current heading (1..4)
                db SNAKE_DIRECTION_RIGHT        ; start moving right

snake_head_position:                            ; head cell index
                dw 1                            ; start in row 0, column 1

snake_tail_length:                              ; number of tail segments
                dw 1                            ; start with one

snake_lengthening_remaining:                    ; growth still owed
                dw 10                           ; grow to 11 segments at start

snake_direction_step_table:                     ; index delta per direction
                dw 0                            ; 0 = unused
                dw -MATRIX_WIDTH                ; up: one row up
                dw MATRIX_WIDTH                 ; down: one row down
                dw -1                           ; left: one column left
                dw 1                            ; right: one column right

apple_position:                                 ; apple cell index
                dw -1                           ; -1 = no apple yet

cake_position:                                  ; cake cell index
                dw -1                           ; -1 = no cake yet
