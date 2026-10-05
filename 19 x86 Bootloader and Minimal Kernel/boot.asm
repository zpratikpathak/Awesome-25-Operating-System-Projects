; =============================================================================
; 19 x86 Bootloader and Minimal Kernel - boot.asm
; Real-Mode MBR Boot Sector (16-bit) -> 32-bit Protected Mode Kernel
; =============================================================================

[BITS 16]
[ORG 0x7C00]

start:
    ; 1. Setup segments and stack
    cli                     ; Disable interrupts
    xor ax, ax
    mov ds, ax
    mov es, ax
    mov ss, ax
    mov sp, 0x7C00          ; Stack grows downward from boot sector
    sti                     ; Re-enable interrupts

    ; 2. Print greeting via BIOS INT 10h (AH=0x0E Teletype)
    mov si, msg_real_mode
    call bios_print_string

    ; 3. Load Kernel from Disk (Sector 2) via BIOS INT 13h
    mov ah, 0x02            ; BIOS read sectors
    mov al, 1               ; Number of sectors to read
    mov ch, 0               ; Cylinder 0
    mov cl, 2               ; Sector 2 (1-based, Sector 1 is MBR)
    mov dh, 0               ; Head 0
    mov dl, 0x80            ; Drive 0 (first hard disk)
    mov bx, 0x8000          ; Destination ES:BX = 0x0000:0x8000
    int 0x13
    jc disk_error

    mov si, msg_loaded
    call bios_print_string

    ; 4. Enable A20 Line (Fast A20 Gate via System Port 0x92)
    in al, 0x92
    or al, 2
    out 0x92, al

    ; 5. Load Global Descriptor Table (GDT)
    cli
    lgdt [gdt_descriptor]

    ; 6. Switch to Protected Mode (Set PE bit in CR0)
    mov eax, cr0
    or eax, 1
    mov cr0, eax

    ; 7. Far Jump to 32-bit Code Segment to flush CPU pipeline
    jmp CODE_SEG:init_pm

disk_error:
    mov si, msg_disk_err
    call bios_print_string
    hlt

; -----------------------------------------------------------------------------
; 16-bit Helper: Print string at DS:SI using BIOS INT 10h
; -----------------------------------------------------------------------------
bios_print_string:
    lodsb
    or al, al
    jz .done
    mov ah, 0x0E
    mov bh, 0
    mov bl, 0x07
    int 0x10
    jmp bios_print_string
.done:
    ret

; -----------------------------------------------------------------------------
; Global Descriptor Table (Flat 4GB memory model)
; -----------------------------------------------------------------------------
gdt_start:
    ; Null Descriptor (mandatory 8 zero bytes)
    dd 0x00000000
    dd 0x00000000

gdt_code:
    ; Base=0x00000000, Limit=0xFFFFF, Type=Code (Execute/Read), Ring 0
    dw 0xFFFF       ; Limit 0:15
    dw 0x0000       ; Base 0:15
    db 0x00         ; Base 16:23
    db 10011010b    ; Access byte: Present=1, Priv=0, Code=1, Exec=1, Read=1
    db 11001111b    ; Flags (4KB gran, 32-bit) + Limit 16:19
    db 0x00         ; Base 24:31

gdt_data:
    ; Base=0x00000000, Limit=0xFFFFF, Type=Data (Read/Write), Ring 0
    dw 0xFFFF       ; Limit 0:15
    dw 0x0000       ; Base 0:15
    db 0x00         ; Base 16:23
    db 10010010b    ; Access byte: Present=1, Priv=0, Data=1, Write=1
    db 11001111b    ; Flags (4KB gran, 32-bit) + Limit 16:19
    db 0x00         ; Base 24:31
gdt_end:

gdt_descriptor:
    dw gdt_end - gdt_start - 1  ; GDT size (limit)
    dd gdt_start                ; GDT base address

CODE_SEG equ gdt_code - gdt_start
DATA_SEG equ gdt_data - gdt_start

; -----------------------------------------------------------------------------
; 16-bit String Data
; -----------------------------------------------------------------------------
msg_real_mode db "[MBR] Real Mode 16-bit BIOS active...", 0x0D, 0x0A, 0
msg_loaded    db "[MBR] Loaded sector 2 to 0x8000. Switching to Protected Mode...", 0x0D, 0x0A, 0
msg_disk_err  db "[MBR] Disk read error!", 0x0D, 0x0A, 0

; Pad MBR to exactly 510 bytes
times 510 - ($ - $$) db 0
; Boot signature
dw 0xAA55

; =============================================================================
; Sector 2: 32-bit Minimal Protected Mode Kernel Entry (Loaded at 0x8000)
; =============================================================================
[BITS 32]
init_pm:
    ; Set segment selectors to 32-bit GDT Data descriptor
    mov ax, DATA_SEG
    mov ds, ax
    mov ss, ax
    mov es, ax
    mov fs, ax
    mov gs, ax
    mov esp, 0x90000        ; Set up 32-bit stack top

    ; Jump to Kernel entry at 0x8000 (loaded by BIOS INT 13h)
    jmp kernel_main

kernel_main:
    ; Write string directly to VGA Text Video Buffer at 0x000B8000
    ; Format: [ASCII char, Attribute byte] (0x0F = White on Black, 0x0A = Light Green)
    mov edx, 0x000B8000     ; VGA text buffer base
    mov esi, kmsg_pm

.vga_loop:
    mov al, [esi]
    or al, al
    jz .halt
    mov ah, 0x0F            ; Color attribute: White on Black
    mov [edx], ax           ; Write character and attribute word
    add edx, 2
    inc esi
    jmp .vga_loop

.halt:
    hlt
    jmp .halt

kmsg_pm db "Minimal x86 32-bit Protected Mode Kernel Online! [VGA @ 0xB8000]", 0
