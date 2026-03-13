# MPU Demo — STM32 Nucleo-L476RG

Dự án demo thực hành **MPU (Memory Protection Unit)** trên vi điều khiển STM32L476RG (Cortex-M4, PMSAv7).  
Minh hoạ toàn bộ quy trình: phân quyền vùng nhớ, chuyển đổi Privileged/Unprivileged, gating qua SVC, bảo vệ ngăn xếp và tích hợp FreeRTOS.

---

## Phần cứng

| Thông tin | Giá trị |
|---|---|
| Board | NUCLEO-L476RG |
| MCU | STM32L476RGTx (LQFP64) |
| Core | Cortex-M4F, PMSAv7 MPU |
| Flash | 1 024 KB @ `0x0800_0000` |
| SRAM1 | 96 KB @ `0x2000_0000` |
| SRAM2 | 32 KB @ `0x1000_0000` |
| Clock | HSI 16 MHz → PLL → 80 MHz |
| UART | USART2, PA2 (TX) / PA3 (RX), **115200 8N1** — qua ST-Link USB VCP |
| LED | LD2 — PA5 |
| Button | B1 (User) — PC13, EXTI falling |

---

## Kết nối UART

1. Cắm cable USB vào **CN1** (ST-Link, cổng phía trên board).  
2. Windows nhận cổng **STMicroelectronics STLink Virtual COM Port** (COMx).  
3. Mở PuTTY / TeraTerm: **115200 baud, 8 data bits, No parity, 1 stop bit, No flow control**.  
4. Nhấn **Enter** — board in banner + `CLI> ` ngay lập tức.

> **Không cần thêm dây UART-TTL rời.** PA2/PA3 đã được kết nối nội bộ với ST-Link.

---

## Sử dụng CLI

```
============================================================
   MPU Demo  -  Nucleo-L476RG  (Cortex-M4, PMSAv7)
============================================================
  [1] MPU Basic     - RO region, trigger MemManage Fault
  [2] Priv Switch   - Priv->Unpriv, MPU blocks access
  [3] SVC Gate      - Elevate/Demote via SVC
  [4] FreeRTOS      - Per-task privilege  (starts scheduler)
  [5] Stack Guard   - MPU stack overflow detection

CLI>
```

| Thao tác | Kết quả |
|---|---|
| Gõ `1`–`5` + Enter | Chạy demo tương ứng |
| Nhấn **Enter** / `?` / Space | Hiện lại banner + menu |
| Nhấn **B1** (button) | Advance demo theo thứ tự `1→2→3→5→4` |
| Nhấn **B1** trong Demo 4 | Reset board |

---

## Bảng phân vùng bộ nhớ

### Memory Map tổng thể (STM32L476RG)

```
Địa chỉ          Kích thước   Vùng          Mô tả
─────────────────────────────────────────────────────────────────
0x0000_0000      512 MB       Code           Code region (alias Flash)
0x0800_0000      1 024 KB     FLASH          Chương trình (Flash)
0x0FFF_FFFF      ...          (end Flash)
0x1000_0000      32 KB        SRAM2          SRAM2 (CCM / tùy chọn)
0x2000_0000      96 KB        SRAM1          Stack, Heap, Data, BSS
0x4000_0000      ...          Peripherals    APB1/APB2/AHB peripherals
0xE000_0000      ...          System         CoreSight, SCB, MPU, SysTick
```

### Biến đặc biệt dùng trong Demo

| Biến | Địa chỉ (relative) | Căn chỉnh | Kích thước | Vai trò |
|---|---|---|---|---|
| `protected_buffer[256]` | SRAM1 (runtime) | 1 024 B | 1 KB | Vùng nhớ bị bảo vệ bởi MPU |
| `stack_guard_zone[32]`  | SRAM1 (runtime) | 32 B     | 32 B | Vùng bẫy stack overflow |
| `demo5_fake_stack[64]`  | SRAM1 (runtime) | 4 B      | 256 B | Stack giả (phía trên guard zone) |

---

## Chi tiết cấu hình MPU theo từng Demo

### Demo 1 — MPU Basic (`MPU_Config_BasicRO`)

**Mục tiêu:** Vùng `protected_buffer` là Read-Only ngay cả cho Privileged. Ghi vào → MemManage Fault.

| Region | Base Address | Kích thước | AP (Access Permission) | Priv Read | Priv Write | Unpriv Read | Unpriv Write | Execute |
|---|---|---|---|---|---|---|---|---|
| **R0** — `protected_buffer` | `&protected_buffer` | 1 KB | `PRIV_RO` (AP=101) | ✅ | ❌ FAULT | ❌ | ❌ FAULT | ❌ XN |
| *(Background)* | toàn bộ còn lại | — | PRIVDEFENA | ✅ | ✅ | ❌ | ❌ | — |

**Kịch bản:**
1. Ghi buffer *trước khi* bật MPU → OK.
2. Bật MPU → đọc OK, LED sáng.
3. Ghi vào buffer → **MemManage Fault** → handler ghi log MMFAR/CFSR → LED nhấp nháy.

---

### Demo 2 — Privilege Switch (`MPU_Config_PrivOnly`)

**Mục tiêu:** Khi hạ xuống Unprivileged, code không thể đọc/ghi `protected_buffer`.

| Region | Base Address | Kích thước | AP | Priv Read | Priv Write | Unpriv Read | Unpriv Write | Execute |
|---|---|---|---|---|---|---|---|---|
| **R0** — Flash | `0x0800_0000` | 1 MB | `PRIV_RO_URO` (AP=110) | ✅ | ❌ | ✅ | ❌ | ✅ |
| **R1** — SRAM | `0x2000_0000` | 128 KB | `FULL_ACCESS` (AP=011) | ✅ | ✅ | ✅ | ✅ | ❌ XN |
| **R2** — `protected_buffer` | `&protected_buffer` | 1 KB | `PRIV_RW` (AP=001) | ✅ | ✅ | ❌ | ❌ FAULT | ❌ XN |
| *(Background)* | toàn bộ còn lại | — | PRIVDEFENA | ✅ | ✅ | ❌ | ❌ | — |

> R2 có số region cao hơn R1 nên **override** R1 cho địa chỉ `protected_buffer`.

**Kịch bản:**
1. Privileged ghi buffer → OK.
2. `SwitchToUnprivileged()` — set `CONTROL.nPRIV = 1`.
3. Unprivileged ghi buffer → **MemManage Fault** → handler khôi phục Privileged.

---

### Demo 3 — SVC Gate (cùng `MPU_Config_PrivOnly`)

**Mục tiêu:** Chỉ được phép truy cập buffer thông qua cổng SVC (Supervisor Call).

Cấu hình MPU **giống Demo 2**. Điểm khác biệt là cơ chế kiểm soát quyền:

| Thao tác | Lệnh | Kết quả |
|---|---|---|
| `svc_elevate()` — SVC #1 | Set `CONTROL.nPRIV = 0` | → Privileged |
| Truy cập `protected_buffer` | — | ✅ OK |
| `svc_demote()` — SVC #2 | Set `CONTROL.nPRIV = 1` | → Unprivileged |
| Truy cập `protected_buffer` trực tiếp | — | ❌ MemManage Fault |

**Luồng SVC trong `SVC_Handler` (`stm32l4xx_it.c`):**
- SVC #1 → `CONTROL &= ~1` (Privileged)
- SVC #2 → `CONTROL |= 1` (Unprivileged)

---

### Demo 4 — FreeRTOS Integration (cùng `MPU_Config_PrivOnly`)

**Mục tiêu:** Hai task có mức quyền khác nhau, cùng truy cập buffer được bảo vệ.

| Task | Priority | Quyền | Cơ chế truy cập buffer |
|---|---|---|---|
| `StartTask02` (myTask02) | Normal | **Privileged** | Ghi trực tiếp `protected_buffer[0]++` |
| `StartTask03` (myTask03) | Normal | **Unprivileged** | Đọc qua `svc_elevate()` → đọc → `svc_demote()` |
| `StartDefaultTask` | Normal | Normal | Monitor button → NVIC_SystemReset() |

Cấu hình MPU giống Demo 2/3 — Region 2 bảo vệ buffer khỏi Unprivileged.

---

### Demo 5 — Stack Guard (`MPU_Config_StackGuard`)

**Mục tiêu:** MPU phát hiện stack overflow bằng vùng "bẫy" No Access.

| Region | Base Address | Kích thước | AP | Priv Read | Priv Write | Unpriv Read | Unpriv Write | Execute |
|---|---|---|---|---|---|---|---|---|
| **R0** — `stack_guard_zone` | `&stack_guard_zone` | 32 B | `NO_ACCESS` (AP=000) | ❌ FAULT | ❌ FAULT | ❌ FAULT | ❌ FAULT | ❌ XN |
| *(Background)* | toàn bộ còn lại | — | PRIVDEFENA | ✅ | ✅ | ❌ | ❌ | — |

```
Bố cục vùng nhớ (địa chỉ tăng dần):
┌──────────────────────────────┐ ← stack_guard_zone[0]  (aligned 32B)
│  GUARD ZONE  32B  NO ACCESS  │   ← Bất kỳ ghi/đọc → MemManage Fault
├──────────────────────────────┤ ← demo5_fake_stack[0]
│  FAKE STACK  256B  (RW OK)   │   ← Mô phỏng stack task
└──────────────────────────────┘
```

**Kịch bản:**
1. Ghi `demo5_fake_stack[0]` → OK.
2. Ghi vào `stack_guard_zone[16]` (giả lập overflow) → **MemManage Fault**.
3. Handler in MMFAR (địa chỉ vi phạm nằm trong guard zone).

---

## Bảng tóm tắt AP (Access Permission) — PMSAv7

| AP[2:0] | Macro HAL | Priv | Unpriv | Ghi chú |
|---|---|---|---|---|
| `000` | `MPU_REGION_NO_ACCESS` | ❌ | ❌ | Hoàn toàn cấm |
| `001` | `MPU_REGION_PRIV_RW` | RW | ❌ | Demo 2/3/4 buffer |
| `010` | `MPU_REGION_PRIV_RW_URO` | RW | RO | — |
| `011` | `MPU_REGION_FULL_ACCESS` | RW | RW | Demo 2/3/4 SRAM |
| `101` | `MPU_REGION_PRIV_RO` | RO | ❌ | Demo 1 buffer |
| `110` | `MPU_REGION_PRIV_RO_URO` | RO | RO | Demo 2/3/4 Flash |

> **XN (Execute Never):** Tất cả SRAM region đều bật XN để ngăn code injection.  
> **PRIVDEFENA:** Được bật ở tất cả config — background region cho phép Privileged truy cập toàn bộ bộ nhớ không bị MPU region nào cover.

---

## Cấu trúc thư mục

```
Demo/
├── Core/
│   ├── Inc/
│   │   ├── main.h
│   │   ├── FreeRTOSConfig.h
│   │   └── stm32l4xx_it.h
│   └── Src/
│       ├── main.c          ← Logic demo + MPU config + CLI
│       ├── freertos.c      ← FreeRTOS boilerplate
│       └── stm32l4xx_it.c  ← SVC_Handler, MemManage_Handler
├── Drivers/
│   └── STM32L4xx_HAL_Driver/
├── Middlewares/
│   └── FreeRTOS/
├── STM32L476RGTX_FLASH.ld  ← Linker script
├── Demo.ioc                ← STM32CubeMX config
└── README.md               ← File này
```

---

## Build & Flash

Dự án dùng **STM32CubeIDE**.

1. Mở STM32CubeIDE → **File → Open Projects from File System** → chọn thư mục `Demo/`.
2. **Project → Build All** (hoặc `Ctrl+B`).
3. Kết nối board → **Run → Debug** (F11) hoặc **Run → Run** (Ctrl+F11).

---

## Lưu ý kỹ thuật

- `demo_print()` dùng `__disable_irq()` để tránh race condition trên buffer UART.
- `MemManage_Handler` phải **tắt MPU + bỏ qua lệnh lỗi** (advance PC bằng cách chỉnh `stacked_pc`) để chương trình tiếp tục chạy sau fault thay vì bị treo.
- Demo 4 (FreeRTOS) **không quay lại menu** sau khi scheduler khởi động — nhấn B1 để reset board.
- `protected_buffer` cần căn chỉnh `1024 B` vì PMSAv7 yêu cầu `BaseAddress` phải là bội số của kích thước region.

----

FLASH (Code + const)
0x08000000 ───────────────────────────────
            .isr_vector
            .text
            .rodata
            program code
0x08100000 ───────────────────────────────


SRAM (Data + stack + heap)
0x20000000 ───────────────────────────────
            .data
            global initialized variables

            .bss
            global variables
              protected_buffer[1024B]
              stack_guard_zone[32B]
              demo5_fake_stack[256B]
              _pbuf[256B]

            heap (nếu dùng)

            FreeRTOS task stacks

            main stack (MSP)

0x20020000 ───────────────────────────────