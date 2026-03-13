# Phần 3: Exception Model, SVC & Context Switch

**← [[02_MPU_Fundamentals|Phần 2: MPU Fundamentals]]** | **[[04_Memory_Layout_Linker|Phần 4: Memory Layout →]]**

---

## 3.1 Exception Model — "Chuông báo động"

### Khái niệm

```
Exception = CPU tạm dừng code đang chạy → nhảy vào handler

Ví von:
  Bạn đang viết code (Thread mode)
    → Chuông báo cháy kêu (Exception)
    → CPU tự động lưu bài đang viết (push stack frame)
    → Chạy đi chữa cháy (Handler mode, Privileged)
    → Chữa xong → quay lại viết tiếp (pop stack frame)
```

### Các loại Exception quan trọng

```mermaid
graph TB
    subgraph "Exception Table"
        E1["#1 Reset<br/>Priority: -3 (cao nhất)"]
        E2["#2 NMI<br/>Priority: -2"]
        E3["#3 HardFault<br/>Priority: -1"]
        E4["#4 MemManage ⭐<br/>MPU violation!"]
        E11["#11 SVCall ⭐<br/>SVC instruction"]
        E14["#14 PendSV ⭐<br/>Context switch!"]
        E15["#15 SysTick<br/>OS tick"]
        E16["#16+ IRQn<br/>Peripheral IRQ"]
    end
    
    style E4 fill:#ff8800,color:white
    style E11 fill:#4488cc,color:white
    style E14 fill:#44bb44,color:white
```

| Exception | Vai trò trong MPU | Khi nào xảy ra |
|-----------|-------------------|-----------------|
| **MemManage (#4)** | Bắt MPU violation | QUAL truy cập MTR RAM |
| **SVCall (#11)** | SVC gate cho JumpTable | QUAL gọi `SVC #1` để elevate |
| **PendSV (#14)** | Context switch | FreeRTOS đổi task |
| **SysTick (#15)** | OS tick trigger | Mỗi 1ms (tick) |

---

## 3.2 Stack Frame — CPU tự push/pop

### Khi Exception xảy ra

```mermaid
sequenceDiagram
    participant Task as 🟡 Task (Thread)
    participant CPU as ⚙️ CPU
    participant Handler as 🔒 Handler
    
    Task->>CPU: Code đang chạy...
    Note over CPU: ⚡ Exception xảy ra!
    CPU->>CPU: 1. Auto PUSH 8 registers<br/>vào stack hiện tại
    CPU->>CPU: 2. Chuyển Handler mode<br/>+ Privileged + MSP
    CPU->>CPU: 3. LR = EXC_RETURN<br/>(magic number)
    CPU->>Handler: 4. PC → Vector Table → Handler
    Handler->>Handler: Xử lý...
    Handler->>CPU: 5. BX LR (EXC_RETURN)
    CPU->>CPU: 6. Auto POP 8 registers
    CPU->>Task: 7. Quay lại Thread mode
```

### Stack Frame Layout (8 registers, 32 bytes)

```
  ┌─────────────────────┐  ← SP trước exception  
  │ xPSR                │  +28    ┐
  │ Return Address (PC) │  +24    │
  │ LR (R14)            │  +20    │  Hardware tự push
  │ R12                 │  +16    │  (8 registers)
  │ R3                  │  +12    │
  │ R2                  │  +8     │
  │ R1                  │  +4     │
  │ R0                  │  +0     ┘
  └─────────────────────┘  ← SP sau push (mới)
  
  💡 CPU tự làm! Software không cần làm gì.
  💡 C function bình thường có thể là ISR handler.
```

---

## 3.3 EXC_RETURN — "Vé quay về"

### Concept

```
Khi vào Handler, LR được set = giá trị "magic" (EXC_RETURN):
  → BX LR trong handler = KHÔNG PHẢI branch thường
  → Mà trigger exception return → CPU auto pop stack frame
```

### Giá trị phổ biến

```
  EXC_RETURN       Ý nghĩa
  ──────────────────────────────────────────────
  0xFFFFFFF9       Return → Thread + MSP (bare-metal)
  0xFFFFFFFD       Return → Thread + PSP ← RTOS task!
  0xFFFFFFF1       Return → Handler (nested ISR)
```

### Tại sao quan trọng?

```mermaid
graph LR
    SVC["SVC_Handler"]
    
    SVC -->|"Check LR bit 2"| CHECK{"bit 2 = ?"}
    CHECK -->|"= 1 (PSP)"| PSP["Đọc stack từ PSP<br/>(RTOS task)"]
    CHECK -->|"= 0 (MSP)"| MSP["Đọc stack từ MSP<br/>(bare-metal)"]
    
    PSP --> EXTRACT["Trích SVC number<br/>từ stack[6]"]
    MSP --> EXTRACT
```

---

## 3.4 SVC — Supervisor Call — "Nút bấm gọi bảo vệ"

### Concept

```
SVC = Controlled entry point từ Unprivileged → Privileged

Ví von:
  Bạn (QUAL, Unprivileged) ở ngoài cổng (user space)
    → Cần vào phòng VIP (MTR RAM)
    → Bấm chuông "SVC #1"
    → Bảo vệ (SVC_Handler, Privileged) mở cửa
    → Kiểm tra: bạn muốn làm gì? SVC number?
    → OK → cấp thẻ VIP tạm (set Privileged)
    → Khi xong → thu lại thẻ (set Unprivileged)
```

### SVC Flow Diagram

```mermaid
sequenceDiagram
    participant QUAL as 🟡 QUAL Task<br/>(Unprivileged)
    participant SVC as 🔒 SVC_Handler<br/>(Privileged)
    participant JT as 📋 JumpTable<br/>(MTR code)
    
    QUAL->>SVC: SVC #1 (Elevate!)
    Note over SVC: Extract SVC# từ stack<br/>Case 1: Set Privileged
    SVC->>QUAL: Return (giờ là Privileged ✅)
    
    QUAL->>JT: Gọi JumpTable function
    Note over JT: Access MTR RAM → OK!
    JT->>QUAL: Return kết quả
    
    QUAL->>QUAL: SVC #2 hoặc __set_CONTROL<br/>(Demote → Unprivileged)
    Note over QUAL: Tiếp tục chạy Unprivileged
    QUAL--xJT: ❌ Access MTR RAM → FAULT!
```

### SVC Number Extraction

```
  Khi CPU chạy "SVC #1":
  
  Memory:    ...  [0xDF01]  [next_instr]  ...
                   SVC #1    ^
                             └── stack[6] = Return Address
  
  Extract: svc_num = ((uint8_t*)stack[6])[-2];  // = 0x01
```

### SVC_Handler Implementation

```c
/* ASM trampoline — xác định stack pointer */
__attribute__((naked))
void SVC_Handler(void)
{
    __asm volatile(
        "TST   LR, #0x04       \n"  // Check EXC_RETURN bit 2
        "ITE   EQ               \n"
        "MRSEQ R0, MSP          \n"  // Caller dùng MSP
        "MRSNE R0, PSP          \n"  // Caller dùng PSP (RTOS task)
        "B     SVC_Handler_C    \n"  // R0 = stack pointer
    );
}

/* C handler — dispatch SVC number */
void SVC_Handler_C(uint32_t *stack)
{
    uint8_t svc_num = ((uint8_t *)stack[6])[-2];
    
    switch (svc_num) {
        case 0:  /* FreeRTOS: vStartFirstTask */
            vPortSVCHandler_C(stack);
            break;
        case 1:  /* ELEVATE: Unpriv → Priv */
            __set_CONTROL(__get_CONTROL() & ~CONTROL_nPRIV_Msk);
            __ISB();
            break;
        case 2:  /* DEMOTE: Priv → Unpriv */
            __set_CONTROL(__get_CONTROL() | CONTROL_nPRIV_Msk);
            __ISB();
            break;
    }
}
```

### JT_CALL Macro — Wrapper cho JumpTable calls

```c
/* svc_gate.h */
static inline void svc_elevate(void) {
    __asm volatile("SVC #1" ::: "memory");
}
static inline void svc_demote(void) {
    __asm volatile("SVC #2" ::: "memory");
}

/* Macro dùng trong QUAL code */
#define JT_CALL_VOID(func, ...)   do {  \
    svc_elevate();                       \
    func(__VA_ARGS__);                   \
    svc_demote();                        \
} while(0)

#define JT_CALL(type, func, ...)  ({    \
    svc_elevate();                       \
    type _ret = func(__VA_ARGS__);       \
    svc_demote();                        \
    _ret;                                \
})

/* Sử dụng */
JT_CALL_VOID(GOS_feedWDG);
uint32_t energy = JT_CALL(uint32_t, JT_GetEnergy);
```

---

## 3.5 Context Switch — "Đổi ca làm việc"

### Tại sao cần PendSV?

```mermaid
sequenceDiagram
    participant TaskA as Task A
    participant Tick as SysTick ISR
    participant ISR as Other ISR
    participant PendSV as PendSV Handler
    participant TaskB as Task B
    
    TaskA->>Tick: ⏰ Tick!
    Note over Tick: Set PendSV pending<br/>(KHÔNG switch ở đây!)
    Tick->>ISR: Có ISR khác pending?
    Note over ISR: Xử lý ISR...
    ISR->>PendSV: Mọi ISR xong → PendSV chạy
    Note over PendSV: 🔄 Context Switch!<br/>Save Task A<br/>Restore Task B
    PendSV->>TaskB: Task B resume!
```

> **PendSV có priority THẤP NHẤT** → chạy SAU tất cả ISR → an toàn cho context switch

### PendSV Handler — Luồng hoạt động

```
  PendSV_Handler:
  ┌─── 1. SAVE Context (Task cũ) ──────────────────────┐
  │  a. Lấy PSP hiện tại (task cũ)                     │
  │  b. STMDB: Push R4-R11 vào task stack               │
  │  c. Push CONTROL register ⭐ (Solution C)           │
  │  d. Lưu PSP vào TCB (Task Control Block)            │
  └────────────────────────────────────────────────────┘
  
  ┌─── 2. SWITCH Task ─────────────────────────────────┐
  │  e. Gọi vTaskSwitchContext()                        │
  │     → pxCurrentTCB trỏ sang task mới               │
  └────────────────────────────────────────────────────┘
  
  ┌─── 3. RESTORE Context (Task mới) ──────────────────┐
  │  f. Lấy PSP từ TCB task mới                         │
  │  g. Pop CONTROL register ⭐ (Solution C)            │
  │  h. LDMIA: Pop R4-R11 từ task stack mới             │
  │  i. Set PSP = stack task mới                         │
  └────────────────────────────────────────────────────┘
  
  → BX LR: Exception return → HW auto pop R0-R3, R12, LR, PC, xPSR
  → Task mới resume!
```

### Stack Frame hoàn chỉnh (với CONTROL)

```
  Địa chỉ cao
  ┌─────────────────────┐  ← Task stack top
  │   ... task data ... │
  ├─────────────────────┤  ← PSP trước exception
  │ xPSR               │  +60  ┐
  │ PC (Return Addr)    │  +56  │
  │ LR                  │  +52  │  Hardware auto push
  │ R12                 │  +48  │  (8 registers)
  │ R3                  │  +44  │
  │ R2                  │  +40  │
  │ R1                  │  +36  │
  │ R0                  │  +32  ┘
  ├─────────────────────┤  ← PSP sau HW push
  │ R11                 │  +28  ┐
  │ R10                 │  +24  │
  │ R9                  │  +20  │
  │ R8                  │  +16  │  Software push
  │ R7                  │  +12  │  (PendSV handler)
  │ R6                  │  +8   │
  │ R5                  │  +4   │
  │ R4                  │  +0   ┘
  ├─────────────────────┤
  │ CONTROL             │  ⭐ Solution C thêm!
  ├─────────────────────┤  ← PSP lưu trong TCB
  │   ... free stack .. │
  └─────────────────────┘
  Địa chỉ thấp
```

### 4 dòng ASM thêm vào PendSV — "Solution C Magic"

```asm
;; ═══ TRONG PHẦN SAVE (sau STMDB R4-R11) ═══
    MRS     R3, CONTROL           ; LINE 1: Đọc CONTROL task cũ
    STMDB   R0!, {R3}            ; LINE 2: Push CONTROL vào stack

;; ═══ TRONG PHẦN RESTORE (trước LDMIA R4-R11) ═══
    LDMIA   R0!, {R3}            ; LINE 3: Pop CONTROL từ stack
    MSR     CONTROL, R3           ; LINE 4: Ghi CONTROL cho task mới
    ISB                           ; Flush pipeline
```

### Trực quan: Context Switch giữ Privilege Level

```mermaid
graph TB
    subgraph "Context Switch Flow"
        A["🟢 MTR Task<br/>CONTROL = 0x02<br/>(Privileged + PSP)"]
        B["🔄 PendSV Handler"]
        C["🟡 QUAL Task<br/>CONTROL = 0x03<br/>(Unprivileged + PSP)"]
    end
    
    A -->|"1. Save R4-R11<br/>2. Save CONTROL=0x02<br/>3. Save PSP"| B
    B -->|"4. Restore PSP<br/>5. Restore CONTROL=0x03<br/>6. Restore R4-R11"| C
    
    style A fill:#44bb44,color:white
    style B fill:#4488cc,color:white
    style C fill:#ffaa00,color:white
```

**Kết quả**: Mỗi task có privilege level **riêng**, được bảo toàn qua context switch!

---

## 3.6 Chi phí hiệu năng

| Thành phần | Chi phí |
|-----------|---------|
| SVC #1 (elevate) | ~12-20 cycles (exception entry/exit) |
| svc_demote (CONTROL + ISB) | ~4-6 cycles |
| **Tổng mỗi JT_CALL** | **~16-26 cycles @ 160MHz ≈ 160ns** |
| JumpTable function (RTOS, Flash, AES) | 500 – 100,000+ cycles |
| **Overhead tổng** | **< 0.001% CPU time** |

> ISR latency **KHÔNG bị ảnh hưởng** — không cần `__disable_irq`!

---

## 3.7 Tóm tắt Phần 3

```
┌──────────────────────────────────────────────────────┐
│  Exception Model:                                     │
│  → HW tự push/pop 8 registers (zero SW overhead)     │
│  → Handler mode = LUÔN Privileged                     │
│                                                      │
│  SVC = "Cửa kiểm soát" Unpriv → Priv:               │
│  → SVC #1 = Elevate (vào VIP)                        │
│  → SVC #2 = Demote (ra khỏi VIP)                     │
│  → JT_CALL macro bọc mọi JumpTable call              │
│                                                      │
│  Context Switch (PendSV):                             │
│  → Chỉ thêm 4 dòng ASM cho CONTROL save/restore     │
│  → Mỗi task giữ privilege level riêng                │
│  → Chi phí: ~10 cycles thêm (negligible)              │
└──────────────────────────────────────────────────────┘
```

---

**Tiếp theo →** [[04_Memory_Layout_Linker|Phần 4: Memory Layout & Linker Script]]
