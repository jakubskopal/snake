; ---------------------------------------------------------------------------
; Keyboard input, game pacing and a pseudo-random number generator, all
; built on BIOS services (INT 16h keyboard, INT 1Ah timer tick, ~18.2 Hz).
; ---------------------------------------------------------------------------

; ---------------------------------------------------------------------------
; check_key_or_wait - wait 4 timer ticks (~220 ms) while polling the keyboard.
; Only the first key pressed during the wait is kept; the rest stay queued.
; Out: AL = ASCII of that key, or 0 if none.  Clobbers EBX, ECX, DX, AH.
; ---------------------------------------------------------------------------
check_key_or_wait:
                        xor ax, ax              ; AH = 0: read tick count; AL = 0
                        mov [pressed_key], al   ; no key yet this frame
                        int 1ah                 ; CX:DX = ticks since midnight
                        shl ecx, 16             ; move CX into the upper half
                        mov cx, dx              ; ECX = full 32-bit tick count

                        mov ebx, ecx            ; EBX = now
                        add ebx, 4              ; EBX = deadline, 4 ticks ahead

.loop:
                        push ebx                ; keep the deadline safe across BIOS calls
                        cmp byte [pressed_key], 0 ; already have a key?
                        jnz .already_registered ; yes - just keep waiting

                        mov ah, 01h             ; INT 16h: check for keystroke
                        int 16h                 ; ZF = 1 if the buffer is empty
                        jz .no_key              ; nothing pressed

                        xor ah, ah              ; INT 16h: read keystroke
                        int 16h                 ; AL = ASCII, AH = scan code

                        mov [pressed_key], al   ; remember it

.already_registered:
.no_key:
                        xor ax, ax              ; AH = 0: read tick count
                        int 1ah                 ; CX:DX = ticks since midnight
                        shl ecx, 16             ; CX into the upper half
                        mov cx, dx              ; ECX = current tick count

                        pop ebx                 ; EBX = deadline
                        cmp ecx, ebx            ; reached it yet?
                        jl .loop                ; no - keep polling

                        mov al, [pressed_key]   ; return the key (or 0)
                        ret                     ; done

pressed_key:                                    ; key caught during this wait
                        db 0                    ; 0 = none

; ---------------------------------------------------------------------------
; random_init - seed the generator with the current BIOS tick count.
; Clobbers AX, ECX, DX.
; ---------------------------------------------------------------------------
random_init:
                        xor ax, ax              ; AH = 0: read tick count
                        int 1ah                 ; CX:DX = ticks since midnight
                        shl ecx, 16             ; CX into the upper half
                        mov cx, dx              ; ECX = 32-bit tick count
                        mov [seed], ecx         ; use it as the seed
                        ret                     ; done

; ---------------------------------------------------------------------------
; random - linear congruential generator (glibc-style constants):
;   seed = seed * 1103515245 + 12345  (mod 2^32)
; Out: AX = seed mod 32768 (0..32767), upper EAX = 0.
; Clobbers EBX, EDX (both returned as 0).
; ---------------------------------------------------------------------------
random:
                        mov eax, [seed]         ; EAX = current seed
                        mov ebx, 1103515245     ; LCG multiplier
                        mul ebx                 ; EDX:EAX = EAX * EBX
                        add eax, 12345          ; LCG increment (mod 2^32)
                        mov [seed], eax         ; store the new seed

                        xor edx, edx            ; EDX:EAX = seed, ready to divide
                        mov ebx, 32768          ; divisor
                        div ebx                 ; EAX = quotient, EDX = remainder (0..32767)
                        xor eax, eax            ; clear EAX
                        mov ax, dx              ; AX = remainder = result
                        xor edx, edx            ; tidy up: EDX = 0
                        xor ebx, ebx            ; tidy up: EBX = 0
                        ret                     ; done

seed:                                           ; LCG state
                        dd 0                    ; set by random_init
