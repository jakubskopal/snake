; ---------------------------------------------------------------------------
; COM1 serial output via the BIOS, INT 14h.
;
; QEMU can pipe this port straight to a file or its own stdout, which gives the
; program a voice on a machine with no display - useful for automated checks
; and for printf-style debugging once there is more code to debug.
;
; We are in real mode with the BIOS intact, so INT 14h does the UART
; programming for us: two calls instead of a dozen OUT instructions, and no
; divisor arithmetic or FIFO control bits to get wrong.
;
; The cost is the baud rate.  INT 14h AH=00h encodes it in three bits and tops
; out at 9600 - there is no way to ask for 115200 through this interface.  It
; makes no practical difference here: QEMU hands the bytes straight to a file
; descriptor and never emulates the line speed, so the characters arrive as
; fast as they are written either way.
; ---------------------------------------------------------------------------

COM1 equ 0                          ; INT 14h numbers the ports from 0

; Line parameters for AH=00h, packed into AL:
;   bits 7-5  baud   (111 = 9600, the fastest this call offers)
;   bits 4-3  parity (00  = none)
;   bit  2    stop   (0   = 1 stop bit)
;   bits 1-0  data   (11  = 8 bits)
COM1_9600_8N1 equ 0xe3

; ---------------------------------------------------------------------------
; serial_init - COM1 at 9600 baud, 8N1.
; ---------------------------------------------------------------------------
serial_init:
    push ax                         ; preserve AX
    push dx                         ; preserve DX

    mov ah, 0x00                    ; initialise port
    mov al, COM1_9600_8N1           ; line parameters
    mov dx, COM1                    ; port number
    int 0x14                        ; BIOS serial service

    pop dx                          ; restore DX
    pop ax                          ; restore AX
    ret                             ; done

; ---------------------------------------------------------------------------
; serial_putc - send the byte in AL.
;
; The BIOS waits for the transmitter itself and reports trouble in AH bit 7.
; Nothing useful can be done about a failed write here - there is no second
; console to complain to - so the status is discarded along with AX.
; ---------------------------------------------------------------------------
serial_putc:
    push ax                         ; preserve AX (BIOS returns status in AH)
    push dx                         ; preserve DX

    mov ah, 0x01                    ; transmit the character in AL
    mov dx, COM1                    ; port number
    int 0x14                        ; BIOS serial service

    pop dx                          ; restore DX
    pop ax                          ; restore AX, discarding the status
    ret                             ; done

; ---------------------------------------------------------------------------
; serial_puts - send the NUL-terminated string at SI to COM1.
; ---------------------------------------------------------------------------
serial_puts:
    push si                         ; preserve SI
    push ax                         ; preserve AX
.next:
    mov al, [si]                    ; AL = next character
    test al, al                     ; NUL terminator?
    jz   .done                      ; yes - finished
    call serial_putc                ; send it
    inc  si                         ; advance to the next character
    jmp  .next                      ; loop
.done:
    pop ax                          ; restore AX
    pop si                          ; restore SI
    ret                             ; done
