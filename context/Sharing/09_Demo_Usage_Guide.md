# Hướng dẫn sử dụng Demo MPU — Nucleo-L476RG

---

## 1. Yêu cầu phần cứng

| Thành phần | Mô tả |
|---|---|
| Board | **NUCLEO-L476RG** |
| Kết nối | USB Micro-B (cấp nguồn + ST-LINK debug + Virtual COM Port) |
| Terminal | PuTTY / Tera Term / bất kỳ terminal nào hỗ trợ Serial |
| Baud rate | **115200**, 8N1 |

> Board chỉ cần cắm USB — không cần phần cứng ngoài.

---

## 2. Build & Flash

1. Mở project trong **STM32CubeIDE**
2. Build: `Project → Build All` (Ctrl+B)
3. Flash: `Run → Debug` (F11) hoặc `Run → Run` (Ctrl+F11)
4. Mở **Serial Terminal** trên COM port của ST-LINK (115200 baud)

---

## 3. Cách điều khiển Demo

### Hai cách chọn demo:

| Cách | Mô tả |
|------|-------|
| **Button B1** (nút xanh trên board) | Nhấn lần lượt để chạy theo thứ tự: **1 → 2 → 3 → 5 → 4** |
| **UART** (gõ từ terminal) | Gõ số **1** – **5** để chọn demo bất kỳ |

### Khi boot, terminal hiển thị:

```
============================================================
   MPU Demo  -  Nucleo-L476RG  (Cortex-M4, PMSAv7)
============================================================
  Button B1 : advance demos  1 -> 2 -> 3 -> 5 -> 4
  UART input: type 1-5 to pick a demo directly
============================================================

  [1] MPU Basic     - RO region, trigger MemManage Fault
  [2] Priv Switch   - Priv->Unpriv, MPU blocks access
  [3] SVC Gate      - Elevate/Demote via SVC
  [4] FreeRTOS      - Per-task privilege  (starts scheduler)
  [5] Stack Guard   - MPU stack overflow detection

  >> Press B1 or type 1-5:
```

---

## 4. Chi tiết từng Demo

### Demo 1: MPU Basic — Read-Only Region

**Mục tiêu:** Cấu hình 1 MPU region Read-Only, trigger MemManage Fault khi ghi.

**Flow trên terminal:**

```
  [1] Buffer init: 0xCAFEBABE  (before MPU)
  [2] MPU ON : Region 0 = buffer 1KB, PRIV READ-ONLY
  [3] Read test : 0xCAFEBABE  --> OK           ← LED sáng
  [4] Write test: writing 0xDEADDEAD ...
  [5] >>> MemManage Fault TRIGGERED! <<<        ← LED nhấp nháy
      MMFAR = 0x200004xx
      CFSR  = 0x00000082
  [OK] Demo 1 complete. MPU disabled.
```

**Quan sát:**
- LED LD2 **sáng** khi đọc thành công
- LED LD2 **nhấp nháy nhanh** khi fault xảy ra
- Sau fault, chương trình **tự recovery** (không treo)

**Giải thích cho audience:**
- MPU Region 0 bảo vệ buffer 1KB = Read-Only
- Privileged code đọc OK, ghi → MemManage Fault
- Register `MMFAR` cho biết địa chỉ vi phạm
- Register `CFSR` bit `MMARVALID + DACCVIOL` = data access violation

---

### Demo 2: Privilege Switch — Priv/Unpriv Enforce

**Mục tiêu:** Chuyển từ Privileged → Unprivileged, MPU chặn Unpriv access.

**Flow trên terminal:**

```
  [1] MPU ON :
      R0: Flash  1MB   Priv/Unpriv RO + Exec
      R1: SRAM 128KB   Full Access
      R2: Buffer 1KB   Priv RW / Unpriv NA
  [2] Privileged write: 0x11111111  --> OK
      CONTROL = 0x0  (nPRIV=0)                  ← LED sáng
  [3] Switching to Unprivileged ...
  [4] >>> MemManage Fault from Unprivileged! <<< ← LED nhấp nháy
      MMFAR = 0x200004xx
      CONTROL restored = 0x0 (Privileged)
  [OK] Demo 2 complete. Privileged restored.
```

**Giải thích cho audience:**
- 3 MPU regions: Flash (code), SRAM (stack/data), Buffer (protected)
- Privileged ghi buffer OK (Region 2: Priv RW)
- `CONTROL.nPRIV = 1` → Unprivileged → ghi buffer → FAULT!
- PRIVDEFENA: vùng không có MPU region → chỉ Privileged truy cập

---

### Demo 3: SVC Gate — Elevate / Demote

**Mục tiêu:** Unprivileged code dùng SVC để xin quyền truy cập có kiểm soát.

**Flow trên terminal:**

```
  [1] MPU config = Demo 2 (buffer Priv-only)
      Initial buffer = 0xAAAAAAAA
  [2] Switching to Unprivileged ...
  [3] SVC Elevate -> write 0xBBBBBBBB  --> OK    ← LED sáng
      CONTROL = 0x0 (Privileged)
  [4] SVC Demote -> back to Unprivileged          ← LED tắt
  [5] Direct write WITHOUT SVC gate ...
  [6] >>> MemManage Fault! Direct access blocked. <<< ← LED nhấp nháy
      Only SVC-gated access works.
  [OK] Demo 3 complete.
```

**Giải thích cho audience:**
- `SVC #1` → Handler mode → set `CONTROL.nPRIV = 0` → return = Privileged
- `SVC #2` → Handler mode → set `CONTROL.nPRIV = 1` → return = Unprivileged
- Truy cập qua SVC gate → OK (như JumpTable trong project thật)
- Truy cập trực tiếp → FAULT! (bảo vệ hoạt động)

---

### Demo 5: Stack Guard — MPU Stack Overflow Detection

**Mục tiêu:** Dùng MPU để phát hiện stack overflow ngay lập tức.

**Flow trên terminal:**

```
  Memory layout:
    Guard zone  @ 0x200001xx  (32B, NO ACCESS)
    Fake stack  @ 0x200001xx  (grows down toward guard)
  [1] MPU Region 0 = guard zone -> NO ACCESS
  [2] Write fake stack: 0x12345678  --> OK        ← LED sáng
  [3] Simulating stack overflow into guard zone ...
  [4] >>> MemManage Fault! Stack overflow DETECTED! <<< ← LED nhấp nháy
      MMFAR = 0x200001xx  (inside guard zone)
      In production: log task ID + safe reset
  [OK] Demo 5 complete.
```

**Giải thích cho audience:**
- Guard zone (32 bytes) đặt ngay dưới stack → `NO ACCESS`
- Stack grow down → overflow = ghi vào guard → FAULT!
- Phát hiện **chính xác** khi nào overflow (không phụ thuộc FreeRTOS software check)
- Production: log task ID + controlled reset

---

### Demo 4: FreeRTOS Integration — Per-task Privilege

**Mục tiêu:** 2 FreeRTOS tasks chạy xen kẽ với access pattern khác nhau.

> ⚠️ **Demo 4 khởi động FreeRTOS scheduler — không quay lại menu.**
> Nhấn **B1** để reset board khi xong.

**Flow trên terminal:**

```
  MPU configured (same as Demo 2/3).
  Task PRIV  : direct buffer access, 500 ms cycle
  Task UNPRIV: SVC-gated access,    1000 ms cycle
  Press B1 to RESET board when done.

  [PRIV]   buffer=1      CONTROL=0x2         ← LED toggle
  [PRIV]   buffer=2      CONTROL=0x2
  [UNPRIV] read=2        (SVC gate)  CONTROL=0x3
  [PRIV]   buffer=3      CONTROL=0x2
  [PRIV]   buffer=4      CONTROL=0x2
  [UNPRIV] read=4        (SVC gate)  CONTROL=0x3
  ...
```

**Quan sát:**
- LED LD2 nhấp nháy mỗi **500 ms** (Privileged task đang chạy)
- Task `[PRIV]` truy cập buffer **trực tiếp** (có quyền)
- Task `[UNPRIV]` truy cập buffer **qua SVC gate** (phải xin phép)
- Xen kẽ output: 2 dòng PRIV → 1 dòng UNPRIV (vì 500ms vs 1000ms)
- **Nhấn B1 để reset board** khi demo xong

**Giải thích cho audience:**
- `CONTROL = 0x2` = Thread mode + PSP + Privileged
- `CONTROL = 0x3` = Thread mode + PSP + Unprivileged
- Task PRIV: truy cập trực tiếp → Region 2 (Priv RW) → OK
- Task UNPRIV: SVC #1 elevate → read → SVC #2 demote
- Production: dùng FreeRTOS MPU port hoặc modify PendSV để save/restore CONTROL per-task

---

## 5. Thứ tự gợi ý khi trình bày

| Bước | Demo | Thời gian | Điểm nhấn |
|:----:|:----:|:---------:|-----------|
| 1 | Demo 1 | ~3 phút | MPU cơ bản, MemManage Fault |
| 2 | Demo 2 | ~3 phút | Privilege mode, CONTROL register |
| 3 | Demo 3 | ~4 phút | SVC mechanism, JumpTable pattern |
| 4 | Demo 5 | ~2 phút | Ứng dụng thực tế: stack guard |
| 5 | Demo 4 | ~5 phút | FreeRTOS integration, 2 tasks |
| | **Tổng** | **~17 phút** | |

---

## 6. Xử lý sự cố

| Vấn đề | Giải pháp |
|--------|-----------|
| Terminal không hiện gì | Kiểm tra COM port, baud 115200 |
| Board treo sau fault | Nhấn nút **Reset đen** (B2) trên board |
| Demo 4 xong muốn quay lại | Nhấn **B1** (reset) hoặc nút Reset B2 |
| Build lỗi SVC_Handler duplicate | Đảm bảo `#define vPortSVCHandler SVC_Handler` đã bị comment trong FreeRTOSConfig.h |

---

## 7. Các file đã thay đổi

| File | Thay đổi |
|------|----------|
| `Core/Src/main.c` | Demo logic, MPU configs, menu UI, task implementations |
| `Core/Src/stm32l4xx_it.c` | Recoverable MemManage, custom SVC dispatcher, EXTI handler |
| `Core/Inc/FreeRTOSConfig.h` | Remove SVC mapping, increase heap to 15 KB |
