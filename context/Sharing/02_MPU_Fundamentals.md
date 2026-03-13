# Phần 2: MPU Fundamentals — Cách MPU hoạt động

**← [[01_Giới_thiệu_và_ARM_Privilege|Phần 1: Giới thiệu]]** | **[[03_Exception_SVC_ContextSwitch|Phần 3: Exception & SVC →]]**

---

## 2.1 Vị trí MPU trong kiến trúc CPU

MPU nằm **giữa CPU core và Bus** — kiểm tra **mọi** memory access trước khi cho phép đi qua.

```mermaid
graph TB
    subgraph "CPU Core"
        IF["📖 Instruction Fetch"]
        DR["📝 Data Read/Write"]
    end
    
    IF --> MPU
    DR --> MPU
    
    MPU{"🛡️ MPU<br/>Region Table"}
    
    MPU -->|"✅ Match + AP OK"| BUS["🔀 Bus Matrix"]
    MPU -->|"❌ Violation!"| FAULT["⚡ MemManage Fault"]
    
    BUS --> FLASH["💾 Flash"]
    BUS --> SRAM["📦 SRAM"]
    BUS --> PERIPH["⚙️ Peripheral"]
    
    style MPU fill:#4488cc,color:white
    style FAULT fill:#ff4444,color:white
```

### Đặc điểm quan trọng

| Đặc điểm | Chi tiết |
|-----------|----------|
| **Zero-cost** | Access hợp lệ → 0 cycle overhead |
| **Instant fault** | Access vi phạm → MemManage Fault ngay lập tức |
| **Chỉ check CPU** | DMA bypass MPU hoàn toàn! |
| **Software config** | Cấu hình bằng code, enforce bằng phần cứng |

---

## 2.2 PMSAv7 vs PMSAv8 — Cortex-M4 vs Cortex-M33

> **Lưu ý**: Dự án dùng Cortex-M33 (PMSAv8), demo dùng STM32F407 (Cortex-M4, PMSAv7). Bảng dưới giúp phân biệt.

```
╔═══════════════════╦══════════════════════╦══════════════════════╗
║  Feature          ║  PMSAv7 (Cortex-M4)  ║  PMSAv8 (Cortex-M33)║
╠═══════════════════╬══════════════════════╬══════════════════════╣
║  Addressing       ║  Base + Size         ║  Base + Limit        ║
║  Size constraint  ║  Power-of-2 aligned! ║  Bất kỳ (32B align)  ║
║  Subregions       ║  8 subregion/region  ║  Không có            ║
║  Registers        ║  RBAR + RASR         ║  RBAR + RLAR         ║
║  Memory Attr      ║  TEX + S + C + B     ║  MAIR (8 slots)      ║
║  Max regions      ║  8 (thường)          ║  8 hoặc 16           ║
║  Background map   ║  PRIVDEFENA          ║  PRIVDEFENA (giống)  ║
╚═══════════════════╩══════════════════════╩══════════════════════╝
```

### Trực quan: Power-of-2 vs Base+Limit

```
PMSAv7 (Cortex-M4):
  Muốn bảo vệ 200KB RAM → phải dùng 256KB region (lãng phí 56KB!)
  
  0x20000000  ├─────── 256KB region ────────┤
              │████████ 200KB dùng ████████ │
              │░░░░░░░░  56KB lãng phí ░░░░│ ← Wasted!
  0x2003FFFF  ├─────────────────────────────┤

PMSAv8 (Cortex-M33):
  Muốn bảo vệ 200KB RAM → đặt chính xác 200KB!
  
  0x20000000  ├── 200KB region ──┤
              │████████████████████│  ← Chính xác!
  0x20031FFF  ├──────────────────┤
```

---

## 2.3 MPU Region — "Ổ khóa cho từng phòng"

### Khái niệm Region

```
Mỗi MPU region = 1 "luật" cho 1 vùng nhớ:

  ┌───────────────────────────────────────────┐
  │  Region N                                  │
  │  ┌─────────────┐  ┌─────────────────────┐ │
  │  │ Base Address │  │ Limit/Size Address  │ │
  │  └─────────────┘  └─────────────────────┘ │
  │  ┌──────────┐  ┌────────┐  ┌───────────┐  │
  │  │ AP       │  │ XN     │  │ Mem Attr  │  │
  │  │(Quyền    │  │(Cấm    │  │(Loại bộ   │  │
  │  │ truy cập)│  │execute)│  │ nhớ)      │  │
  │  └──────────┘  └────────┘  └───────────┘  │
  │  ┌──────────┐                              │
  │  │ EN       │  Enable/Disable              │
  │  └──────────┘                              │
  └───────────────────────────────────────────┘
```

### Region Overlap — Luật ưu tiên

```mermaid
graph TB
    subgraph "Ví dụ: 2 regions overlap"
        R0["Region 0: Toàn bộ SRAM<br/>🔴 No Access"]
        R1["Region 1: QUAL RAM<br/>🟢 Read/Write"]
    end
    
    ADDR["Access 0x20050000<br/>(QUAL RAM)"]
    
    ADDR -->|"Match R0"| R0
    ADDR -->|"Match R1"| R1
    
    R1 -->|"Region 1 > Region 0<br/>→ Region 1 THẮNG"| OK["✅ Cho phép RW"]
    
    style R0 fill:#ff4444,color:white
    style R1 fill:#44bb44,color:white
    style OK fill:#44bb44,color:white
```

> **Quy tắc**: Khi 2+ regions cover cùng 1 địa chỉ → **region number CAO HƠN thắng**

---

## 2.4 Access Permission (AP) — "Ai được vào?"

### Bảng AP cho PMSAv8 (Cortex-M33)

```
  AP[1:0]    Privileged      Unprivileged     Dùng cho
  ─────────────────────────────────────────────────────
  0b00       Read/Write      ❌ No Access     ← MTR RAM
  0b01       Read/Write      Read/Write       ← QUAL RAM
  0b10       Read-Only       ❌ No Access     
  0b11       Read-Only       Read-Only        ← Flash code
```

### Bảng AP cho PMSAv7 (Cortex-M4) — dùng trong Demo

```
  AP[2:0]    Privileged      Unprivileged     Dùng cho
  ─────────────────────────────────────────────────────
  000        ❌ No Access    ❌ No Access     (cấm tất cả)
  001        Read/Write      ❌ No Access     ← Vùng bảo vệ
  010        Read/Write      Read-Only
  011        Read/Write      Read/Write       ← Vùng chung
  101        Read-Only       ❌ No Access
  110        Read-Only       Read-Only        ← Flash
  111        Read-Only       Read-Only
```

### Trực quan: AP kết hợp Privilege Level

```mermaid
graph LR
    subgraph "MTR RAM (AP: Priv RW / Unpriv NA)"
        direction TB
        M1["🟢 MTR Task<br/>(Privileged)"] -->|"✅ RW OK"| MRAM["💰 MTR RAM"]
        M2["🟡 QUAL Task<br/>(Unprivileged)"] -->|"❌ BLOCKED"| MRAM
        M3["🔒 ISR<br/>(Handler=Priv)"] -->|"✅ RW OK"| MRAM
    end
    
    style MRAM fill:#4488cc,color:white
    style M2 fill:#ff8800,color:white
```

---

## 2.5 PRIVDEFENA — "Background Map"

### Khái niệm

```
PRIVDEFENA = Privileged Default Enable (bit 2 của MPU->CTRL)

Khi address KHÔNG match bất kỳ region nào:
  ┌─────────────────┬──────────────────────────────────┐
  │ PRIVDEFENA = 1  │ Privileged → dùng default map    │
  │                 │ Unprivileged → FAULT              │
  ├─────────────────┼──────────────────────────────────┤
  │ PRIVDEFENA = 0  │ Privileged → FAULT               │
  │                 │ Unprivileged → FAULT              │
  └─────────────────┴──────────────────────────────────┘
```

### Trực quan: PRIVDEFENA = 1 (Khuyến nghị cho dự án)

```
    ┌─────────────────────────────────────────────────┐
    │                  Bản đồ Bộ nhớ                   │
    │                                                  │
    │  0x08000000  ┌─────────────────┐                 │
    │              │ Flash           │  Không có region │
    │              │                 │  → PRIVDEFENA:   │
    │              │                 │    Priv: RO ✅   │
    │              │                 │    Unpriv: ❌    │
    │              └─────────────────┘                 │
    │  0x20000000  ┌─────────────────┐                 │
    │              │ MTR RAM         │  Region 0:      │
    │              │                 │  AP=Priv RW/NA  │
    │              │                 │    Priv: RW ✅   │
    │              │                 │    Unpriv: ❌    │
    │              └─────────────────┘                 │
    │  0x20050000  ┌─────────────────┐                 │
    │              │ QUAL RAM        │  Region 1:      │
    │              │                 │  AP=Priv+Unp RW │
    │              │                 │    Priv: RW ✅   │
    │              │                 │    Unpriv: RW ✅ │
    │              └─────────────────┘                 │
    │  0x40000000  ┌─────────────────┐                 │
    │              │ Peripheral      │  Không có region │
    │              │                 │  → PRIVDEFENA:   │
    │              │                 │    Priv: RW ✅   │
    │              │                 │    Unpriv: ❌    │
    │              └─────────────────┘                 │
    └─────────────────────────────────────────────────┘

    Kết quả: Chỉ cần 2 regions! ISR/Peripheral tự động OK!
```

---

## 2.6 Memory Attributes (Loại bộ nhớ)

### Tại sao cần phân loại?

```mermaid
graph LR
    subgraph "Normal Memory (RAM, Flash)"
        N1["✅ CPU có thể cache"]
        N2["✅ CPU có thể reorder access"]
        N3["✅ CPU có thể merge access"]
    end
    
    subgraph "Device Memory (Peripheral)"
        D1["❌ KHÔNG cache"]
        D2["❌ KHÔNG reorder"]
        D3["❌ Mỗi access = 1 bus transaction"]
    end
```

| Loại | Dùng cho | Đặc điểm |
|------|----------|-----------|
| **Normal, Write-Back** | RAM (SRAM) | Nhanh nhất, cache + reorder OK |
| **Normal, Write-Through** | Flash | Cache OK, ghi thẳng |
| **Device-nGnRE** | Peripheral registers | Mỗi ghi = 1 lần, đúng thứ tự |

### PMSAv7 (M4): TEX + S + C + B

```
  TEX  C  B    Loại bộ nhớ
  000  0  0    Strongly-ordered (Device, strict nhất)
  000  0  1    Device (shared)
  000  1  0    Normal, Write-Through, No Write-Allocate  
  000  1  1    Normal, Write-Back, No Write-Allocate
  001  1  1    Normal, Write-Back, Write-Allocate ← Dùng cho RAM
```

### PMSAv8 (M33): MAIR (đơn giản hơn)

```c
/* Slot 0: Normal RAM */
ARM_MPU_SetMemAttr(0, ARM_MPU_ATTR(
    ARM_MPU_ATTR_MEMORY_(1,1,1,1),   // Outer: WB, R/W Allocate
    ARM_MPU_ATTR_MEMORY_(1,1,1,1))); // Inner: WB, R/W Allocate

/* Slot 1: Device Peripheral */
ARM_MPU_SetMemAttr(1, ARM_MPU_ATTR(
    ARM_MPU_ATTR_DEVICE,
    ARM_MPU_ATTR_DEVICE_nGnRE));
```

---

## 2.7 Cấu hình MPU — Code minh họa

### Cortex-M4 (PMSAv7) — cho Demo STM32F407

```c
void MPU_Config(void)
{
    HAL_MPU_Disable();
    
    MPU_Region_InitTypeDef MPU_Init = {0};
    
    /* Region 0: Bảo vệ một vùng RAM — Priv RW, Unpriv No Access */
    MPU_Init.Enable           = MPU_REGION_ENABLE;
    MPU_Init.Number           = MPU_REGION_NUMBER0;
    MPU_Init.BaseAddress      = 0x20000000;
    MPU_Init.Size             = MPU_REGION_SIZE_256KB;    // Power-of-2!
    MPU_Init.AccessPermission = MPU_REGION_PRIV_RW;       // AP = 001
    MPU_Init.IsBufferable     = MPU_ACCESS_BUFFERABLE;
    MPU_Init.IsCacheable      = MPU_ACCESS_CACHEABLE;
    MPU_Init.IsShareable      = MPU_ACCESS_NOT_SHAREABLE;
    MPU_Init.TypeExtField     = MPU_TEX_LEVEL1;
    MPU_Init.SubRegionDisable = 0x00;
    MPU_Init.DisableExec      = MPU_INSTRUCTION_ACCESS_DISABLE;
    
    HAL_MPU_ConfigRegion(&MPU_Init);
    
    /* Enable MPU + PRIVDEFENA */
    HAL_MPU_Enable(MPU_PRIVILEGED_DEFAULT);
}
```

### Cortex-M33 (PMSAv8) — cho dự án thực

```c
void MPU_Config(void)
{
    ARM_MPU_Disable();
    
    /* Memory Attributes */
    ARM_MPU_SetMemAttr(0, ARM_MPU_ATTR(/*Normal WB*/...));
    
    /* Region 0: MTR RAM — Priv RW, Unpriv NA */
    ARM_MPU_SetRegion(0,
        ARM_MPU_RBAR(0x20000000, ARM_MPU_SH_NON, 0, 0, 1),
        ARM_MPU_RLAR(0x2003FFFF, 0));
    
    /* Region 1: QUAL RAM — Priv+Unpriv RW */
    ARM_MPU_SetRegion(1,
        ARM_MPU_RBAR(0x20050000, ARM_MPU_SH_NON, 0, 1, 1),
        ARM_MPU_RLAR(0x2009E7FF, 0));
    
    ARM_MPU_Enable(MPU_CTRL_PRIVDEFENA_Msk);
    __DSB(); __ISB();
}
```

---

## 2.8 Lưu ý quan trọng (Pitfalls)

```
⚠️ 1. PHẢI disable MPU trước khi config
     → Config khi MPU enabled → có thể tự fault!

⚠️ 2. __DSB() + __ISB() sau khi enable MPU
     → Đảm bảo config có hiệu lực ngay

⚠️ 3. Region base/limit alignment
     → M4: power-of-2, M33: 32-byte aligned

⚠️ 4. DMA không bị check bởi MPU
     → DMA bypass MPU hoàn toàn

⚠️ 5. PPB (0xE0000000+) luôn Privileged-only
     → NVIC, SysTick, MPU, SCB luôn accessible cho Priv
     → Không cần MPU region cho PPB
```

---

## 2.9 Tóm tắt Phần 2

```mermaid
mindmap
  root((MPU))
    Region
      Base Address
      Size/Limit
      Access Permission
      Memory Attributes
      Execute Never
    AP - Access Permission
      Priv RW / Unpriv NA
      Priv RW / Unpriv RW
      Read-Only variants
    PRIVDEFENA
      1 = Priv fallback OK
      0 = Tất cả phải có region
    PMSAv7 vs PMSAv8
      M4: Power-of-2
      M33: Base+Limit flexible
    Config Flow
      Disable MPU
      Set Memory Attr
      Set Regions
      Enable MPU
      DSB + ISB
```

> **Key takeaway**: MPU chia bộ nhớ thành **regions** với **quyền truy cập** riêng. Khi kết hợp với **Privileged/Unprivileged**, ta có thể **chặn hoàn toàn** việc QUAL truy cập MTR RAM bằng phần cứng.

---

**Tiếp theo →** [[03_Exception_SVC_ContextSwitch|Phần 3: Exception Model, SVC & Context Switch]]
