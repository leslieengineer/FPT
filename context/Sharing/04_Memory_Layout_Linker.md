# Phần 4: Memory Layout & Linker Script

**← [[03_Exception_SVC_ContextSwitch|Phần 3: Exception & SVC]]** | **[[05_Fault_Handling|Phần 5: Fault Handling →]]**

---

## 4.1 Linker là gì? — "Kiến trúc sư phân phòng"

### Khái niệm

```
Source (.c)  →  Compiler  →  Object (.o)  →  Linker  →  Binary (.bin)
                                               ↑
                                         Linker Script
                                         (bản vẽ bộ nhớ)

Linker quyết định:
  ✅ Code (.text) đặt ở đâu trong Flash
  ✅ Data (.data, .bss) đặt ở đâu trong RAM  
  ✅ Stack, heap vị trí nào
  ✅ Section đặc biệt (noinit, privileged_functions, ...)
```

### Ví von: Xây tòa nhà

```mermaid
graph TB
    subgraph "Source Files = Phòng riêng lẻ"
        S1["📄 mtr_main.c"]
        S2["📄 qual_main.c"]
        S3["📄 hal_driver.c"]
    end
    
    subgraph "Compiler = Thợ xây"
        O1["📦 mtr_main.o"]
        O2["📦 qual_main.o"]
        O3["📦 hal_driver.o"]
    end
    
    subgraph "Linker + Script = Kiến trúc sư"
        L["🏗️ Sắp xếp vào<br/>đúng tầng/phòng"]
    end
    
    subgraph "Binary = Tòa nhà hoàn chỉnh"
        F["🏢 firmware.bin<br/>Flash + RAM layout"]
    end
    
    S1 --> O1
    S2 --> O2
    S3 --> O3
    O1 --> L
    O2 --> L
    O3 --> L
    L --> F
```

---

## 4.2 Memory Layout — Dự án thực

### Bản đồ bộ nhớ tổng quan

```
  FLASH (1MB)                          SRAM (640KB)
  ┌─────────────────┐ 0x08000000      ┌─────────────────┐ 0x20000000
  │  Bootloader     │                  │                 │
  │  + Keys + Sig   │                  │  MTR RAM        │ ~253.5 KB
  ├─────────────────┤                  │  .bss + .data   │
  │                 │                  │  heap + stack   │
  │  QUAL Code      │ ~104KB          │  (Đo lường,     │
  │  + Jump Table   │                  │   calibration)  │
  │  QUAL           │                  ├─────────────────┤ ~0x2003F600
  ├─────────────────┤                  │  MTR NoInit     │ ~2.5 KB
  │                 │                  │  (Giữ qua reset)│
  │  MTR Code       │ ~232KB          ├─────────────────┤ 0x20040000
  │  + Reset Vector │                  │                 │
  │  + JumpTable    │                  │  GAP (Guard)    │ 64 KB
  │  (0x0801E300)   │                  │  (Vùng đệm)    │
  ├─────────────────┤                  │                 │
  │  CSPN           │                  ├─────────────────┤ 0x20050000
  │  (Bảo mật)      │                  │                 │
  └─────────────────┘                  │  QUAL RAM       │ 314 KB
                                       │  .bss + .data   │
                                       │  (Xử lý sự kiện)│
                                       │                 │
                                       └─────────────────┘ ~0x2009E800
```

### Trực quan: MPU Regions ánh xạ lên Memory Map

```mermaid
graph TB
    subgraph "SRAM với MPU Regions"
        R0["🔴 Region 0: MTR RAM<br/>0x20000000 - 0x2003FFFF<br/>AP: Priv RW / Unpriv NA<br/>256KB"]
        GAP["⚫ GAP (Guard Zone)<br/>0x20040000 - 0x2004FFFF<br/>Không region → PRIVDEFENA<br/>64KB"]
        R1["🟢 Region 1: QUAL RAM<br/>0x20050000 - 0x2009E7FF<br/>AP: Priv RW / Unpriv RW<br/>314KB"]
    end
    
    MTR["🟢 MTR Task (Priv)"]
    QUAL["🟡 QUAL Task (Unpriv)"]
    ISR_["🔒 ISR (Handler)"]
    
    MTR -->|"✅ RW"| R0
    MTR -->|"✅ RW"| R1
    QUAL -->|"❌ FAULT"| R0
    QUAL -->|"✅ RW"| R1
    QUAL -->|"❌ FAULT"| GAP
    ISR_ -->|"✅ RW (Priv)"| R0
    
    style R0 fill:#ff4444,color:white
    style GAP fill:#333333,color:white
    style R1 fill:#44bb44,color:white
```

---

## 4.3 ARM Scatter File (.sct)

### Cú pháp cơ bản

```
; ARM Compiler scatter file
LR_name base_address size {         ; Load Region (trong Flash)
    ER_name base_address size {     ; Execution Region (chạy ở đâu)
        pattern (section)           ; Nội dung đặt ở đây
    }
}
```

### Scatter File cho dự án (Solution C)

```
; Solution C: MPU static, chỉ cần phân vùng MTR/QUAL rõ ràng

LR_ROM 0x08000000 0x00100000 {

    ;── Flash ─────────────────────────────────────
    ER_ROM 0x08000000 0x00100000 {
        *.o (RESET, +First)         ; Vector table
        *(InRoot$$Sections)         ; Compiler init
        .ANY (+RO)                  ; Tất cả code + const
    }

    ;── MTR RAM ───────────────────────────────────
    ; MPU Region 0: Priv RW, Unpriv NA, XN
    RW_MTR 0x20000000 0x00040000 {
        mtr_*.o (+RW +ZI)           ; MTR module data
    }

    ;── GAP (guard) ───────────────────────────────
    ; 0x20040000 - 0x2004FFFF: không đặt gì!
    ; → wild pointer vào đây = FAULT

    ;── QUAL RAM ──────────────────────────────────
    ; MPU Region 1: Priv RW, Unpriv RW, XN
    RW_QUAL 0x20050000 0x0004E800 {
        qual_*.o (+RW +ZI)          ; QUAL module data
    }

    ;── Stack & Heap ──────────────────────────────
    ARM_LIB_STACK 0x2009E000 EMPTY 0x0800 {}
    ARM_LIB_HEAP  0x2009C000 EMPTY 0x2000 {}
}
```

---

## 4.4 GNU Linker Script (.ld) — cho STM32CubeIDE

### Cú pháp cơ bản

```ld
MEMORY {
    FLASH (rx)      : ORIGIN = 0x08000000, LENGTH = 1M
    MTR_RAM (rwx)   : ORIGIN = 0x20000000, LENGTH = 256K
    QUAL_RAM (rwx)  : ORIGIN = 0x20050000, LENGTH = 314K
}

SECTIONS {
    .text : { *(.text*) *(.rodata*) } > FLASH
    
    .mtr_data : {
        _mtr_start = .;
        *(.mtr_data*) *(.mtr_bss*)
        . = ALIGN(32);
        _mtr_end = .;
    } > MTR_RAM AT > FLASH
    
    .qual_data : {
        _qual_start = .;
        *(.qual_data*) *(.qual_bss*)
        . = ALIGN(32);
        _qual_end = .;
    } > QUAL_RAM AT > FLASH
}
```

### So sánh ARM .sct vs GNU .ld

| Concept | ARM .sct | GNU .ld |
|---------|----------|---------|
| Load region | `LR_name addr size` | `AT > FLASH` |
| Exec region | `ER_name addr size` | `> RAM` |
| Section match | `*.o (+RO)` | `*(.text*)` |
| No-init | `UNINIT` | `(NOLOAD)` |
| Align | `ALIGN n` | `. = ALIGN(n);` |
| Symbol export | Auto | `_sym = .;` |

---

## 4.5 Section Placement — Đặt biến vào đúng vùng

### Trong code C

```c
/* Đặt biến vào MTR section */
__attribute__((section(".mtr_data")))
uint32_t mtr_calibration[64];

/* Đặt biến vào QUAL section */
__attribute__((section(".qual_data")))
uint32_t qual_event_buffer[256];

/* NoInit — giữ giá trị qua reset */
__attribute__((section(".noinit")))
uint32_t crash_log[64];    // Không bị fill zero khi startup!
```

### Alignment cho MPU

```c
/* MPU yêu cầu alignment:
   PMSAv7 (M4): size-aligned (power-of-2)
   PMSAv8 (M33): 32-byte aligned */

__attribute__((aligned(32)))
uint8_t mpu_protected_buffer[1024];
```

---

## 4.6 Linker Symbols — Cầu nối Linker ↔ MPU Config

### Export symbols trong linker script

```ld
.mtr_ram : {
    _mtr_ram_start = .;
    *(.mtr_data*) *(.mtr_bss*)
    . = ALIGN(32);
    _mtr_ram_end = .;
} > MTR_RAM
```

### Sử dụng trong C code

```c
/* Khai báo linker symbols */
extern uint32_t _mtr_ram_start;
extern uint32_t _mtr_ram_end;

void MPU_Config(void)
{
    /* ⚠️ Linker symbol: lấy ADDRESS bằng &symbol */
    uint32_t base  = (uint32_t)&_mtr_ram_start;  // ✅ Đúng
    uint32_t limit = (uint32_t)&_mtr_ram_end - 1; // ✅ RLAR = inclusive
    
    // uint32_t wrong = _mtr_ram_start;  ❌ Sai! Đây là VALUE!
    
    ARM_MPU_SetRegion(0,
        ARM_MPU_RBAR(base, ...),
        ARM_MPU_RLAR(limit, 0));
}
```

### Trực quan: Scatter File → MPU Config pipeline

```mermaid
graph LR
    SCT["📝 Scatter File<br/>(Quyết định DATA<br/>đặt ở đâu)"] 
    -->|"Linker Symbols<br/>_mtr_start, _mtr_end"| 
    CODE["💻 C Code<br/>(MPU_Config)"]
    -->|"Dùng symbols<br/>làm base/limit"| 
    MPU["🛡️ MPU Registers<br/>(Enforce access)"]
    
    style SCT fill:#ffaa00,color:black
    style CODE fill:#4488cc,color:white
    style MPU fill:#44bb44,color:white
```

> **Nguyên tắc**: Scatter file & MPU config **PHẢI nhất quán** — data ở đâu thì region ở đó!

---

## 4.7 So sánh Linker: Solution B vs Solution C

```
Solution C (Khuyến nghị — ít thay đổi):
  ┌──────────────────────────────────┐
  │  Flash: Tất cả code gộp chung    │
  │  MTR RAM: mtr_*.o data           │
  │  QUAL RAM: qual_*.o data         │
  │  → Gần như giữ nguyên scatter!   │
  └──────────────────────────────────┘

Solution B (FreeRTOS-MPU — phức tạp):
  ┌──────────────────────────────────┐
  │  Flash phải TÁCH:                │
  │    privileged_functions          │  ← THÊM
  │    freertos_system_calls         │  ← THÊM
  │    app code                      │
  │  RAM phải TÁCH:                  │
  │    privileged_data               │  ← THÊM
  │    app data                      │
  │  → Sửa scatter file PHỨC TẠP!   │
  └──────────────────────────────────┘
```

---

## 4.8 Pitfalls

```
⚠️ 1. Linker symbol là ADDRESS, không phải VALUE
     Sai:  uint32_t addr = _start;
     Đúng: uint32_t addr = (uint32_t)&_start;

⚠️ 2. RLAR limit = end_address - 1 (inclusive)
     Region 0x20000000 - 0x2003FFFF → RLAR = 0x2003FFFF

⚠️ 3. .ANY matching order (ARM scatter)
     Đặt specific patterns TRƯỚC .ANY
     mtr_*.o (+RW) phải TRƯỚC .ANY (+RW)

⚠️ 4. Scatter file vs Runtime MPU phải nhất quán
     Nếu scatter đặt QUAL data vào MTR RAM → MPU vô nghĩa!

⚠️ 5. Stack overflow vào region khác
     Stack grow down → overflow → ghi vào vùng dưới
     → MPU sẽ chặn → bonus: detect stack overflow!
```

---

## 4.9 Tóm tắt Phần 4

| Khái niệm | Mô tả | Vai trò |
|-----------|--------|---------|
| **Linker Script** | Quy định data/code đặt ở đâu | Nền tảng cho MPU regions |
| **Scatter File (.sct)** | ARM Compiler format | Solution C: gần như giữ nguyên |
| **GNU .ld** | GCC/STM32CubeIDE format | Cho STM32F407 demo |
| **Section attribute** | Đặt biến vào section cụ thể | Phân biệt MTR vs QUAL data |
| **Linker Symbols** | Export địa chỉ ra C code | Dùng làm MPU base/limit |
| **NoInit** | Giữ data qua reset | Crash report |

---

**Tiếp theo →** [[05_Fault_Handling|Phần 5: Fault Handling — Xử lý khi vi phạm MPU]]
