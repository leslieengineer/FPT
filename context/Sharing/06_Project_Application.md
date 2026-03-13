# Phần 6: Áp dụng vào dự án — So sánh Solutions & Solution C

**← [[05_Fault_Handling|Phần 5: Fault Handling]]** | **[[07_Demo_STM32F407|Phần 7: Demo STM32F407 →]]**

---

## 6.1 Bài toán dự án

### Bối cảnh

```
Chip: STM32 Cortex-M33 (ARMv8-M), Non-secure mode
FreeRTOS: Quản lý multi-task

2 firmware modules chạy chung 1 chip:
  ┌─────────────────────┐      ┌─────────────────────┐
  │  MTR (Metrology)     │      │  QUAL (Qualimetry)   │
  │  Đo lường điện       │◄─────│  Phát hiện sự kiện   │
  │  CÓ chứng chỉ       │ API  │  KHÔNG cần chứng chỉ │
  │  MID / DLMS          │(JT)  │                      │
  └─────────────────────┘      └─────────────────────┘

Yêu cầu (Jira):
  "Detect when the APP/QUAL accesses MTR RAM by mistake"
```

### Rủi ro nếu không bảo vệ

```mermaid
graph LR
    BUG["🐛 QUAL có bug<br/>(wild pointer)"] 
    --> WRITE["Ghi vào<br/>0x2000xxxx<br/>(MTR RAM)"]
    --> CORRUPT["💀 Ghi đè biến<br/>đo lường"]
    --> WRONG["⚠️ Kết quả<br/>đo sai"]
    --> CERT["🔴 MẤT<br/>CHỨNG CHỈ"]
    
    style BUG fill:#ff8800,color:white
    style CERT fill:#ff0000,color:white
```

---

## 6.2 JumpTable — Ràng buộc quan trọng nhất

### JumpTable là gì?

```
JumpTable = Mảng lệnh "B.W" (Branch Wide) tại 0x0801E300:

  void jumpTableMTR(void) {
      __asm("B.W __main");              // JT[0]
      __asm("B.W GOS_SemaphoreTake");   // JT[1]
      __asm("B.W Storage_Read");        // JT[2]
      ... (~40 functions)
  }

Khi QUAL gọi GOS_SemaphoreTake():
  QUAL code → branch tới JT[1] → B.W → MTR code thật
  → MTR code truy cập MTR RAM (semaphore structure)
  → Return về QUAL
```

### Vấn đề cốt lõi

```mermaid
graph TB
    QUAL["🟡 QUAL Code<br/>(Unprivileged)"]
    JT["📋 JumpTable<br/>B.W = same context!"]
    MTR_CODE["📝 MTR Code<br/>(vẫn Unprivileged!)"]
    MTR_RAM["💰 MTR RAM"]
    
    QUAL -->|"Branch"| JT
    JT -->|"B.W = same privilege"| MTR_CODE
    MTR_CODE -->|"Access"| MTR_RAM
    MTR_RAM -->|"❌ AP = Unpriv NA"| FAULT["⚡ FAULT!"]
    
    style FAULT fill:#ff4444,color:white
```

> **B.W = same context, same privilege level!**
> → Nếu MPU khóa MTR RAM + QUAL chạy Unprivileged → JumpTable function cũng bị FAULT!
> → ~35/40 JT functions CẦN MTR RAM!

### Phân loại JumpTable functions

| Category | Ví dụ | Cần MTR RAM? |
|----------|-------|:------------:|
| RTOS Services | GOS_SemaphoreTake, QueueSend | ✅ Có |
| Crypto | Sha256Init, DecipherCbc | ✅ Có |
| Storage | Storage_Read, Storage_Write | ✅ Có |
| MTR App | HEART_GetConstantConfig | ✅ Có |
| HAL/LL Drivers | LL_TIM_Init, LL_GPIO_Init | ❌ Không |
| Pure Functions | SquareRoot, CRC32 | ❌ Không |

> **Kết luận**: KHÔNG thể block MTR RAM 100% thời gian → phải **tạm mở** khi gọi JumpTable

---

## 6.3 So sánh 3 Solutions

### Tổng quan

```mermaid
graph TB
    subgraph "Solution A: Static MPU (đơn giản nhất)"
        A1["MPU config 1 lần"]
        A2["QUAL chạy Privileged"]
        A3["❌ QUAL có thể tắt MPU"]
        A4["❌ JumpTable FAULT!"]
    end
    
    subgraph "Solution B: FreeRTOS-MPU (phức tạp nhất)"
        B1["MPU dynamic mỗi switch"]
        B2["Task-level isolation"]
        B3["✅ Bảo mật cao nhất"]
        B4["❌ Effort 31-70 giờ"]
    end
    
    subgraph "Solution C: Priv/Unpriv + SVC ⭐"
        C1["MPU static + SVC gate"]
        C2["QUAL = Unprivileged"]
        C3["✅ JT qua SVC gate"]
        C4["✅ Chỉ 4 ASM thêm"]
    end
    
    style A4 fill:#ff4444,color:white
    style B4 fill:#ff8800,color:white
    style C3 fill:#44bb44,color:white
    style C4 fill:#44bb44,color:white
```

### Bảng so sánh chi tiết

| Tiêu chí | Solution A | Solution B | **Solution C** ⭐ |
|-----------|-----------|-----------|:---:|
| MPU config | Static (1 lần) | Dynamic (mỗi switch) | **Static (1 lần)** |
| QUAL privilege | Privileged | Unprivileged | **Unprivileged** |
| JumpTable tương thích? | ❌ | ✅ (SVC) | **✅ (SVC gate)** |
| FreeRTOS port | Không sửa | MPU port (khác hoàn toàn) | **Standard + 4 ASM** |
| Linker script | Không sửa | Phải sửa lớn | **Gần như giữ nguyên** |
| ISR handling | N/A | Tự động (kernel) | **Tự động (Handler=Priv)** |
| Context switch cost | +0 | +50-80 cycles | **+10 cycles** |
| Effort | Thấp | 31-70 giờ | **8-11 ngày** |
| Protection level | N/A (broken) | Enforce (task-level) | **Detect (binary)** |

---

## 6.4 Solution C — Kiến trúc chi tiết

### Nguyên lý hoạt động

```
╔═══════════════════════════════════════════════════════════╗
║  Solution C = MPU Static + Privileged/Unprivileged        ║
║                                                           ║
║  1. MPU regions cấu hình 1 lần, KHÔNG đổi runtime        ║
║  2. QUAL tasks chạy Unprivileged → AP chặn Unpriv        ║
║  3. MTR tasks chạy Privileged → AP cho phép Priv         ║
║  4. ISR chạy Handler mode → tự động Privileged           ║
║  5. JumpTable: SVC elevate → gọi JT → SVC demote        ║
║  6. Context switch: PendSV save/restore CONTROL           ║
╚═══════════════════════════════════════════════════════════╝
```

### Timeline trực quan

```
  Time →
  
  QUAL task (Unprivileged):
  ██████████░░░░░░██████████░░░░░░██████████
  ▲ blocked  ▲ SVC  ▲ blocked  ▲ SVC  ▲ blocked
             elevate             elevate
             ↓                   ↓
  JumpTable call (Privileged):
             ░░░░░░             ░░░░░░
             ▲ MTR               ▲ MTR
             access              access
             OK!                 OK!
  
  ISR fires:
  ▓▓▓▓▓▓▓▓▓▓ Handler mode = auto Privileged → OK
  
  █ = Unprivileged (MPU chặn MTR RAM)
  ░ = Privileged tạm thời (SVC gate)
  ▓ = Handler mode (auto Privileged)
```

### Full SVC Gate Flow

```mermaid
sequenceDiagram
    participant Q as 🟡 QUAL Task<br/>(Unprivileged)
    participant SVC as 🔒 SVC Handler
    participant JT as 📋 JumpTable<br/>(MTR Code)
    participant MTR as 💰 MTR RAM
    
    Note over Q: QUAL code chạy bình thường<br/>Truy cập QUAL RAM → OK<br/>Truy cập MTR RAM → ❌ FAULT
    
    Q->>SVC: SVC #1 (Elevate)
    Note over SVC: nPRIV = 0 → Privileged
    SVC-->>Q: Return (giờ Privileged)
    
    Q->>JT: GOS_SemaphoreTake(sem, 100)
    JT->>MTR: Read semaphore struct ✅
    MTR-->>JT: Data OK
    JT-->>Q: Return result
    
    Q->>Q: __set_CONTROL(nPRIV=1)<br/>Demote → Unprivileged
    
    Note over Q: QUAL code tiếp tục<br/>MTR RAM → ❌ FAULT lại!
```

### Code tích hợp

```c
/* ═══ 1. MPU Config — chạy 1 lần khi startup ═══ */
void MPU_Config_Init(void)
{
    SCB->SHCSR |= SCB_SHCSR_MEMFAULTENA_Msk;  // Enable MemManage
    ARM_MPU_Disable();
    
    /* Region 0: MTR RAM — Priv RW, Unpriv NA */
    ARM_MPU_SetRegion(0,
        ARM_MPU_RBAR(0x20000000, ARM_MPU_SH_NON, 0, 0, 1),
        ARM_MPU_RLAR(0x2003FFFF, 0));
    
    /* Region 1: QUAL RAM — Priv RW, Unpriv RW */
    ARM_MPU_SetRegion(1,
        ARM_MPU_RBAR(0x20050000, ARM_MPU_SH_NON, 0, 1, 1),
        ARM_MPU_RLAR(0x2009E7FF, 0));
    
    ARM_MPU_Enable(MPU_CTRL_PRIVDEFENA_Msk);
    __DSB(); __ISB();
}

/* ═══ 2. QUAL Task — Unprivileged ═══ */
void QUAL_EventTask(void *p)
{
    __asm volatile("SVC #2");  // Demote ngay đầu
    
    for (;;) {
        // QUAL code bình thường — MTR RAM bị chặn
        
        // Gọi JumpTable qua SVC gate
        uint32_t energy;
        JT_CALL_RET(energy, uint32_t, JT_GetEnergy);
        
        process_event(energy);
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}

/* ═══ 3. MTR Task — Privileged (không cần thay đổi) ═══ */
void MTR_MeteringTask(void *p)
{
    for (;;) {
        do_metering();              // Truy cập MTR RAM trực tiếp
        JT_IncrementEnergy(100);
        vTaskDelay(pdMS_TO_TICKS(500));
    }
}
```

---

## 6.5 Ưu nhược điểm Solution C

### Ưu điểm

```mermaid
mindmap
  root((Solution C<br/>Ưu điểm))
    MPU Truly Static
      Config 1 lần
      Không toggle runtime
      Đơn giản, ít bug
    ISR Auto OK
      Handler = Privileged
      Không cần ISR macro
      Zero overhead cho ISR
    FreeRTOS Changes nhỏ
      Standard port
      Chỉ 4 ASM lines
      Không cần MPU port
    JT Calls Natural
      Blocking OK
      Không cần disable_irq
      Macro wrapper đơn giản
    Backward Compatible
      MTR binary không đổi
      ifdef gating OK
      Migration path rõ
```

### Nhược điểm

| Điểm | Chi tiết | Mức ảnh hưởng |
|------|----------|:---:|
| Unprotected window | Trong SVC gate, QUAL tạm Privileged | Thấp (JT = MTR certified code) |
| Manual effort | Mỗi JT call site cần JT_CALL macro | Trung bình |
| PendSV modification | 4 ASM instructions | Thấp |
| DMA bypass | DMA không bị MPU check | Inherent (mọi solution) |
| Binary protection | Không enforce, chỉ detect | Đủ cho yêu cầu Jira |

---

## 6.6 Performance Impact

```
  ┌──────────────────────────────────────────────┐
  │  SVC #1 (elevate)     │  ~12-20 cycles       │
  │  svc_demote()         │  ~4-6 cycles         │
  │  ────────────────────────────────────────     │
  │  Total per JT_CALL    │  ~16-26 cycles       │
  │                       │  ≈ 160ns @ 160MHz    │
  │  ────────────────────────────────────────     │
  │  Typical JT function  │  500-100,000 cycles  │
  │  Overall CPU overhead │  < 0.001%            │
  │  ISR latency impact   │  ZERO ✅             │
  └──────────────────────────────────────────────┘
  
  Không cần __disable_irq → ISR latency KHÔNG bị ảnh hưởng!
```

---

## 6.7 Migration Path — Lộ trình triển khai

```mermaid
graph TB
    P1["Phase 1 ⭐<br/>Static MPU Config<br/>(4 regions, PRIVDEFENA=1)"]
    P2["Phase 2<br/>SVC Handler + JT_CALL<br/>+ MPU_SwitchToUser()"]
    P3["Phase 3<br/>PendSV save/restore<br/>CONTROL (4 ASM)"]
    P4["Phase 4<br/>Audit JT call sites<br/>+ Stress testing"]
    P5["Phase 5 (Optional)<br/>Migrate to Solution B<br/>(if task-level isolation needed)"]
    
    P1 --> P2 --> P3 --> P4 --> P5
    
    style P1 fill:#44bb44,color:white
    style P2 fill:#4488cc,color:white
    style P3 fill:#4488cc,color:white
    style P4 fill:#ffaa00,color:black
    style P5 fill:#888888,color:white
```

---

## 6.8 FreeRTOS-MPU (Solution B) — Khi nào cần?

### Kiến trúc FreeRTOS-MPU

```
  ┌────────────────────────────────────────────────┐
  │              FreeRTOS Kernel                     │
  │         (Privileged, privileged_functions)       │
  │  ┌──────────────────────────────────────────┐   │
  │  │  vTaskSwitchContext, PendSV, SysTick      │   │
  │  │  MPU Config per task (dynamic!)            │   │
  │  └──────────────────────────────────────────┘   │
  ├────────────────────────────────────────────────┤
  │  Task A (Unpriv)         Task B (Unpriv)        │
  │  ┌──────────┐            ┌──────────┐           │
  │  │ MPU:     │            │ MPU:     │           │
  │  │ Region: A│            │ Region: B│           │
  │  │ own RAM  │            │ own RAM  │           │
  │  └──────────┘            └──────────┘           │
  │                                                  │
  │  Context Switch → PendSV RECONFIGURE MPU! ⭐    │
  └────────────────────────────────────────────────┘
```

### So sánh effort

```
  Solution C:                    Solution B:
  ┌─────────────────────┐       ┌─────────────────────────┐
  │ + 4 ASM in PendSV    │       │ + FreeRTOS-MPU port      │
  │ + SVC_Handler         │       │ + Linker script rework   │
  │ + JT_CALL macros     │       │ + xTaskCreateRestricted  │
  │                      │       │ + Stack alignment        │
  │ ~8-11 ngày           │       │ + MPU wrappers           │
  │ Độ khó: 6/10         │       │ + mpu_wrappers_v2.c      │
  └─────────────────────┘       │                         │
                                 │ ~31-70 giờ              │
                                 │ Độ khó: 8/10            │
                                 └─────────────────────────┘
```

### Khi nào chọn Solution B?

```
✅ Chọn Solution B khi:
  - Cần task-level isolation (mỗi task bảo vệ riêng)
  - Yêu cầu bảo mật cao (IEC 61508, SIL)
  - Cần enforce (không chỉ detect)
  - Có đủ effort & experience

✅ Giữ Solution C khi:
  - Detect bugs là đủ (yêu cầu Jira hiện tại)
  - Cần triển khai nhanh
  - Không muốn thay đổi FreeRTOS port
  - Migration path → Solution B sau nếu cần
```

---

## 6.9 Tóm tắt Phần 6

> **Solution C** là lựa chọn tối ưu cho dự án hiện tại:
> - MPU static, không toggle runtime
> - QUAL chạy Unprivileged → MPU chặn MTR RAM bằng phần cứng
> - JumpTable qua SVC gate → hoạt động tự nhiên
> - ISR tự động OK (Handler mode = Privileged)
> - Chỉ thêm 4 dòng ASM vào PendSV
> - Performance overhead < 0.001%
> - Migration path rõ ràng → Solution B nếu cần sau này

---

**Tiếp theo →** [[07_Demo_STM32F407|Phần 7: Demo trên STM32F407]]
