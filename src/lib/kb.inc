check_key_or_wait:
                        xor ax, ax
                        mov [pressed_key], al
                        int 1ah
                        shl ecx, 16
                        mov cx, dx

                        mov ebx, ecx
                        add ebx, 4

.loop:
                        push ebx
                        cmp byte [pressed_key], 0
                        jnz .already_registered

                        mov ah, 01h
                        int 16h
                        jz .no_key

                        xor ah, ah
                        int 16h

                        mov [pressed_key], al
                        
.already_registered:
.no_key:
                        xor ax, ax
                        int 1ah
                        shl ecx, 16
                        mov cx, dx

                        pop ebx
                        cmp ecx, ebx
                        jl .loop

                        mov al, [pressed_key]
                        ret

pressed_key:
                        db 0

random_init:
                        xor ax, ax
                        int 1ah
                        shl ecx, 16
                        mov cx, dx
                        mov [seed], ecx
                        ret

random:
                        mov eax, [seed]
                        mov ebx, 1103515245
                        mul ebx             ; EDX:EAX = EAX * EBX
                        add eax, 12345
                        mov [seed], eax

                        xor edx, edx
                        mov ebx, 32768
                        div ebx             ; EAX = quotient, EDX = remainder (0..32767)
                        xor eax, eax
                        mov ax, dx
                        xor edx, edx
                        xor ebx, ebx
                        ret                        

seed:
                        dd 0
