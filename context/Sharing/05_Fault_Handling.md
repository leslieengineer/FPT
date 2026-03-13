# Phần 5: Fault Handling — Xử lý khi vi phạm MPU

**← [[04_Memory_Layout_Linker|Phần 4: Memory Layout]]** | **[[06_Project_Application|Phần 6: Áp dụng dự án →]]**

---

## 5.1 Fault là gì? — "Chuông báo động"

### Ví von

```
Fault = Chuông báo động khi vi phạm quy tắc

  Bạn (QUAL code) cố mở cửa phòng VIP (MTR RAM)
    mà không có thẻ (Unprivileged)
    → Chuông kêu (MemManage Fault)
    → Bảo vệ (Fault handler) chạy đến
    → Option A: Ghi log + reset (production)
    → Option B: Dừng + báo cáo để debug (development)
```

### Các loại Fault

```mermaid
graph TB
    subgraph "Fault Hierarchy"
        MM["⭐ MemManage Fault (#4)<br/>MPU violation<br/>XN execute"]
        BF["BusFault (#5)<br/>Bus error<br/>Peripheral timeout"]
        UF["UsageFault (#6)<br/>UNDEFINED instruction<br/>DIV/0, alignment"]
        HF["🔴 HardFault (#3)<br/>Default / Escalated<br/>Priority: -1 (cố định)"]
    end
    
    MM -->|"Handler disabled<br/>hoặc same priority"| HF
    BF -->|"Escalate"| HF
    UF -->|"Escalate"| HF
    HF -->|"HardFault cũng lỗi"| LK["💀 LOCKUP!<br/>(Chỉ Watchdog cứu được)"]
    
    style MM fill:#ff8800,color:white
    style HF fill:#ff4444,color:white
    style LK fill:#880000,color:white
```

> **Quan trọng**: PHẢI enable MemManage Fault, nếu không MPU violation → HardFault → mất thông tin chi tiết!

```c
/* Enable MemManage Fault — LUÔN LÀM ĐẦU TIÊN */
SCB->SHCSR |= SCB_SHCSR_MEMFAULTENA_Msk;
```

---

## 5.2 Fault Status Registers — "Camera an ninh"

### Sơ đồ Registers

```
  SCB->CFSR (0xE000ED28) — 32-bit "Camera chính"
  ┌──────────────────────────────────────────────┐
  │ Bit [31:16]  UFSR (UsageFault Status)        │
  │ Bit [15:8]   BFSR (BusFault Status)          │
  │ Bit [7:0]    MMFSR ⭐ (MemManage Status)     │
  └──────────────────────────────────────────────┘
  
  SCB->MMFAR (0xE000ED34) — "Địa chỉ gây fault"
  ┌──────────────────────────────────────────────┐
  │ → Chính xác ADDRESS nào gây lỗi!            │
  │ → Valid khi MMFSR.MMARVALID = 1             │
  └──────────────────────────────────────────────┘
  
  SCB->HFSR (0xE000ED2C) — "Nguyên nhân HardFault"
  ┌──────────────────────────────────────────────┐
  │ Bit 30: FORCED — Escalated từ fault khác     │
  │ → Nếu FORCED = 1 → đọc CFSR để biết gốc    │
  └──────────────────────────────────────────────┘
```

### MMFSR — MemManage Fault Status Register (Quan trọng nhất!)

| Bit | Tên | Ý nghĩa | Khi nào? |
|-----|------|---------|----------|
| [0] | IACCVIOL | Instruction access violation | Execute code ở vùng XN |
| [1] | **DACCVIOL** | **Data access violation** ⭐ | **QUAL đọc/ghi MTR RAM!** |
| [3] | MUNSTKERR | Fault on unstacking | Exception return vào vùng cấm |
| [4] | MSTKERR | Fault on stacking | Stack overflow vào vùng cấm |
| [7] | **MMARVALID** | **MMFAR chứa fault address** | Luôn check bit này trước |

### WĐiều gì xảy ra khi QUAL truy cập MTR RAM

```mermaid
sequenceDiagram
    participant QUAL as 🟡 QUAL Code
    participant MPU as 🛡️ MPU
    participant MM as ⚡ MemManage Handler
    participant LOG as 📋 Crash Report
    
    QUAL->>MPU: *((uint32_t*)0x20001000) = 42
    Note over MPU: Check: 0x20001000 = MTR RAM<br/>Region 0: AP = Priv RW / Unpriv NA<br/>Caller = Unprivileged<br/>→ VIOLATION!
    MPU->>MM: MemManage Fault!
    Note over MM: CFSR.DACCVIOL = 1<br/>CFSR.MMARVALID = 1<br/>MMFAR = 0x20001000<br/>stack[6] = PC (instruction gây lỗi)
    MM->>LOG: Lưu: Fault address + PC + Task name
    MM->>MM: NVIC_SystemReset() hoặc while(1)
```

---

## 5.3 Fault Handler — Development vs Production

### Development: Breakpoint + Debug info

```c
void MemManage_Handler_C(uint32_t *stack)
{
    /* Đọc fault registers */
    volatile uint32_t cfsr  = SCB->CFSR;
    volatile uint32_t mmfar = SCB->MMFAR;
    
    /* Stack frame registers */
    volatile uint32_t r0  = stack[0];
    volatile uint32_t pc  = stack[6];  /* ← Instruction gây fault! */
    volatile uint32_t lr  = stack[5];
    
    /* In ra debug info */
    printf("=== MemManage Fault! ===\n");
    printf("  Fault address: 0x%08X\n", mmfar);
    printf("  Faulting PC:   0x%08X\n", pc);
    printf("  DACCVIOL: %d\n", (cfsr >> 1) & 1);
    
    /* Breakpoint — inspect trong debugger */
    __BKPT(0);
    while (1) {}
}
```

### Production: Crash Report + Reset

```c
/* Crash report structure — đặt ở NoInit section */
typedef struct {
    uint32_t magic;       // 0xDEADBEEF = valid report
    uint32_t cfsr;
    uint32_t mmfar;
    uint32_t pc;          // Instruction gây fault
    uint32_t lr;
    uint32_t timestamp;
} CrashReport_t;

__attribute__((section(".noinit")))
CrashReport_t crash_report;   // Survive qua reset!

void MemManage_Handler_C(uint32_t *stack)
{
    /* Lưu crash report */
    crash_report.magic     = 0xDEADBEEF;
    crash_report.cfsr      = SCB->CFSR;
    crash_report.mmfar     = SCB->MMFAR;
    crash_report.pc        = stack[6];
    crash_report.lr        = stack[5];
    crash_report.timestamp = HAL_GetTick();
    
    /* Clear fault flags */
    SCB->CFSR = SCB->CFSR;
    
    /* Reset! */
    NVIC_SystemReset();
}

/* Sau reset: kiểm tra crash report */
void CheckCrashReport(void)
{
    if (crash_report.magic == 0xDEADBEEF) {
        SendCrashReport(&crash_report);  // Upload qua UART/BLE
        crash_report.magic = 0;           // Clear
    }
}
```

### Trực quan: Production Fault Flow

```mermaid
graph TB
    FAULT["⚡ MemManage Fault"] 
    --> SAVE["💾 Lưu Crash Report<br/>vào NoInit RAM"]
    --> RESET["🔄 System Reset"]
    --> BOOT["🟢 Boot lại"]
    --> CHECK{"Crash report<br/>magic = 0xDEADBEEF?"}
    
    CHECK -->|"Có"| SEND["📡 Upload report<br/>qua UART/BLE/MQTT"]
    CHECK -->|"Không"| RUN["▶️ Chạy bình thường"]
    
    SEND --> CLEAR["🧹 Clear report"]
    CLEAR --> RUN
    
    style FAULT fill:#ff4444,color:white
    style SAVE fill:#ff8800,color:white
    style SEND fill:#4488cc,color:white
    style RUN fill:#44bb44,color:white
```

---

## 5.4 Debug Technique — 4 bước "Khám nghiệm"

### Bước 1: Xác định loại fault

```
Đọc CFSR tại debugger: Memory window → 0xE000ED28

  MMFSR (bits 7:0):   MemManage  → MPU violation
  BFSR  (bits 15:8):  BusFault   → Bus error
  UFSR  (bits 31:16): UsageFault → Undefined instr, DIV/0

  Nếu CFSR = 0 → check HFSR (0xE000ED2C)
  Nếu HFSR.FORCED = 1 → fault đã escalate, CFSR đã clear
```

### Bước 2: Tìm fault address

```
  MemManage: MMFAR (0xE000ED34) nếu MMARVALID = 1
  BusFault:  BFAR  (0xE000ED38) nếu BFARVALID = 1
  
  Ví dụ: MMFAR = 0x20001000
  → QUAL code truy cập MTR RAM tại 0x20001000!
```

### Bước 3: Tìm instruction gây lỗi

```
  1. Đọc stacked PC: stack[6]
  2. Trong debugger: Disassembly → Go to PC address
  3. Hoặc: addr2line -e firmware.elf 0x<PC_value>
  
  → Biết chính xác FILE + LINE đã gây fault!
```

### Bước 4: Fix!

```
  → Nếu QUAL code cố access MTR RAM trực tiếp
    → Bọc bằng JT_CALL macro
  → Nếu wild pointer / buffer overflow
    → Fix bug root cause
  → Nếu stack overflow vào MTR region
    → Tăng stack size cho task
```

---

## 5.5 Edge Cases & Imprecise Faults

### BusFault imprecise — "Bắn trúng nhưng không biết ai bắn"

```
  CPU ghi vào peripheral → write buffer absorb → CPU tiếp tục
  → Peripheral reject → BusFault SAU vài cycles
  → PC đã qua instruction gây lỗi → BFAR = invalid!
```

```c
/* Debug trick: Disable write buffer → imprecise → precise */
/* ⚠️ Chỉ dùng khi debug! Giảm performance */
SCB->ACTLR |= 0x02;  // DISDEFWBUF

/* Sau đó BusFault sẽ precise → BFAR valid */
```

### Stacking error — Stack overflow extreme

```
  Nếu MemManage xảy ra TRONG stacking (MSTKERR):
  → Stack frame KHÔNG VALID → stack[6] (PC) là rác!
  → Thường do task stack overflow vào vùng protected
  → MPU bonus: detect stack overflow bằng phần cứng!
```

---

## 5.6 printf trong Fault Handler — ⚠️ Cẩn thận!

```
printf() trong fault handler có thể:
  ❌ Dùng heap → thêm fault
  ❌ Dùng mutex → deadlock
  ❌ Dùng DMA → unreliable

Giải pháp an toàn:
  ✅ UART polling (chậm nhưng chắc chắn)
  ✅ ITM (SWO debug output)
  ✅ Chỉ lưu vào RAM → upload sau reset
  ✅ Toggle LED / GPIO cho debug nhanh
```

---

## 5.7 Tóm tắt Phần 5

```
┌──────────────────────────────────────────────────────┐
│  Khi QUAL vi phạm MPU:                                │
│                                                      │
│  1. CPU → MemManage Fault (#4)                       │
│  2. CFSR.DACCVIOL = 1                                │
│  3. MMFAR = chính xác địa chỉ vi phạm               │
│  4. stack[6] = PC = instruction gây lỗi              │
│                                                      │
│  Development: Breakpoint + printf debug              │
│  Production:  Crash report → NoInit → Reset → Upload │
│                                                      │
│  ⚠️ PHẢI enable MemManage fault trước!               │
│  ⚠️ PHẢI clear CFSR flags sau khi đọc!              │
│  ⚠️ Watchdog = cứu cánh cuối nếu Lockup!            │
└──────────────────────────────────────────────────────┘
```

---

**Tiếp theo →** [[06_Project_Application|Phần 6: Áp dụng vào dự án thực — Solution C]]
