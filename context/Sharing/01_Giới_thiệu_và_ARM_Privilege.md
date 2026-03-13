# Phần 1: Tại sao cần MPU? & Mô hình Phân quyền ARM

---

## 1.1 Đặt vấn đề — Tại sao cần bảo vệ bộ nhớ?

### Tình huống thực tế

Tưởng tượng bạn có **2 phòng ban** làm việc chung một văn phòng:
- **Phòng Kế toán** (MTR — Metrology): Giữ sổ sách tài chính, cần **chứng chỉ kiểm toán**
- **Phòng Marketing** (QUAL — Qualimetry): Làm báo cáo, dùng số liệu từ Kế toán

> Nếu nhân viên Marketing vô tình sửa sổ kế toán → **mất chứng chỉ**, hậu quả nghiêm trọng!

### Ánh xạ sang MCU

```
┌────────────────────────────────────────────────────┐
│             Chip STM32 (1 CPU, chia sẻ RAM)        │
│                                                    │
│  ┌──────────────┐         ┌──────────────┐         │
│  │  MTR Module   │         │  QUAL Module  │        │
│  │ (Đo lường)    │◄────────│ (Phân tích)   │        │
│  │ Có chứng chỉ  │  API    │ Không cần     │        │
│  │ MID/DLMS      │ (Jump   │ chứng chỉ     │        │
│  └──────┬───────┘  Table)  └──────┬───────┘        │
│         │                         │                 │
│    MTR RAM                   QUAL RAM               │
│    (Dữ liệu đo)             (Dữ liệu xử lý)       │
│                                                    │
│  ⚠️ QUAL có bug → wild pointer → GHI VÀO MTR RAM  │
│  → Kết quả đo sai → MẤT CHỨNG CHỈ!               │
└────────────────────────────────────────────────────┘
```

### Không có MPU vs Có MPU

```mermaid
graph LR
    subgraph "❌ Không có MPU"
        A1[QUAL Code] -->|wild pointer| B1[MTR RAM]
        B1 -->|dữ liệu bị hỏng| C1[💀 Mất chứng chỉ]
        style C1 fill:#ff4444,color:white
    end
    
    subgraph "✅ Có MPU"
        A2[QUAL Code] -->|wild pointer| D2{MPU Check}
        D2 -->|BLOCK!| E2[⚡ MemManage Fault]
        E2 -->|Log & Report| F2[✅ MTR data an toàn]
        style F2 fill:#44bb44,color:white
        style E2 fill:#ff8800,color:white
    end
```

### MPU là gì?

```
MPU = Memory Protection Unit = "Bảo vệ cửa nhà" cho bộ nhớ

╔══════════════════════════════════════════════════╗
║  MPU LÀ:                                        ║
║  ✅ Phần cứng kiểm tra mỗi lần truy cập bộ nhớ ║
║  ✅ Zero-cost khi access hợp lệ (0 cycle thêm)  ║
║  ✅ Fault NGAY LẬP TỨC khi vi phạm             ║
║  ✅ Cấu hình bằng software, enforce bằng HW     ║
║                                                  ║
║  MPU KHÔNG PHẢI:                                 ║
║  ❌ MMU (không có address translation)           ║
║  ❌ Firewall (không detect pattern)              ║
║  ❌ 100% security (DMA bypass, debug bypass)     ║
╚══════════════════════════════════════════════════╝
```

---

## 1.2 Mô hình ARM Privilege — "Hai chiều phân quyền"

### Hình dung đơn giản

Hãy nghĩ ARM CPU có **2 câu hỏi** mỗi khi chạy code:

| Câu hỏi | Chiều | Giá trị |
|----------|-------|---------|
| **"Ai" đang chạy?** | Mode | Thread Mode (ứng dụng) / Handler Mode (interrupt) |
| **"Có quyền gì?"** | Privilege | Privileged (sếp) / Unprivileged (nhân viên) |

### Ma trận Mode × Privilege

```
                    ┌─────────────────────┬─────────────────────┐
                    │    PRIVILEGED        │   UNPRIVILEGED      │
                    │    (Sếp - full)      │   (NV - hạn chế)    │
    ┌───────────────┼─────────────────────┼─────────────────────┤
    │ THREAD MODE   │  ✅ Mặc định reset  │  ✅ QUAL tasks      │
    │ (Ứng dụng)    │  MTR tasks chạy đây │  chạy ở đây         │
    │               │  main(), RTOS tasks  │  (sau set CONTROL)   │
    ├───────────────┼─────────────────────┼─────────────────────┤
    │ HANDLER MODE  │  ✅ ISR, SVC, Fault  │                     │
    │ (Interrupt)   │  LUÔN ở đây!        │  ❌ KHÔNG TỒN TẠI   │
    └───────────────┴─────────────────────┴─────────────────────┘
    
    🔑 Quy tắc vàng: Handler mode = LUÔN LUÔN Privileged
```

### Trực quan hóa bằng ví dụ "Tòa nhà văn phòng"

```mermaid
graph TB
    subgraph "🏢 Tòa nhà ARM CPU"
        subgraph "Tầng Sếp - Handler Mode"
            H1["🔒 ISR Handler<br/>(Luôn Privileged)"]
            H2["🔒 SVC Handler<br/>(Luôn Privileged)"]
            H3["🔒 Fault Handler<br/>(Luôn Privileged)"]
        end
        
        subgraph "Tầng Làm việc - Thread Mode"
            T1["🟢 MTR Task<br/>Privileged<br/>(Thẻ VIP)"]
            T2["🟡 QUAL Task<br/>Unprivileged<br/>(Thẻ thường)"]
        end
    end
    
    T2 -->|"SVC #1 (xin vào VIP)"| H2
    H2 -->|"Cấp thẻ VIP tạm"| T2
    T1 -.->|"Truy cập tự do"| MTR_RAM["💰 MTR RAM<br/>(Phòng VIP)"]
    T2 -.->|"❌ BỊ CHẶN"| MTR_RAM
```

### Privileged vs Unprivileged — Quyền hạn cụ thể

```
╔═══════════════════════════════════════════════════════════╗
║  PRIVILEGED (Sếp)                                        ║
║  ✅ Đọc/ghi MỌI thanh ghi hệ thống (MPU, NVIC, SCB)    ║
║  ✅ Truy cập bất kỳ vùng nhớ nào (nếu MPU cho phép)     ║
║  ✅ Tắt/bật interrupt                                    ║
║  ✅ Sửa CONTROL register (hạ cấp chính mình)             ║
╠═══════════════════════════════════════════════════════════╣
║  UNPRIVILEGED (Nhân viên)                                ║
║  ✅ Truy cập vùng nhớ MPU cho phép                       ║
║  ✅ Gọi SVC để "xin nâng cấp"                            ║
║  ❌ KHÔNG ghi được MPU, NVIC registers                   ║
║  ❌ KHÔNG tự nâng cấp lên Privileged                     ║
║  ❌ KHÔNG tắt được interrupt                              ║
╚═══════════════════════════════════════════════════════════╝
```

---

## 1.3 CONTROL Register — "Thẻ nhân viên"

### Cấu trúc CONTROL Register

```
Bit    Tên      Ý nghĩa                      Giá trị
────────────────────────────────────────────────────────
 0     nPRIV    Not Privileged                0 = Sếp (Privileged)
                                              1 = NV (Unprivileged)
 1     SPSEL    Stack Pointer Select          0 = MSP (Main Stack)
                                              1 = PSP (Process Stack)
 2     FPCA     FP Context Active             (FPU related)
────────────────────────────────────────────────────────

Giá trị phổ biến:
  0x00  →  Privileged + MSP   = Reset mặc định / main()
  0x02  →  Privileged + PSP   = MTR task trong FreeRTOS
  0x03  →  Unprivileged + PSP = QUAL task (bị hạn chế!)
```

### Quy tắc chuyển đổi Privilege

```mermaid
graph LR
    A["🟢 Privileged<br/>(CONTROL.nPRIV = 0)"] 
    B["🟡 Unprivileged<br/>(CONTROL.nPRIV = 1)"]
    
    A -->|"__set_CONTROL(1)<br/>✅ Tự hạ cấp OK"| B
    B -->|"__set_CONTROL(0)<br/>❌ BỊ IGNORE!"| B
    B -->|"SVC / ISR<br/>✅ Qua Handler Mode"| C["🔒 Handler<br/>(Privileged)"]
    C -->|"Exception Return"| A
    
    style A fill:#44bb44,color:white
    style B fill:#ffaa00,color:white  
    style C fill:#4444bb,color:white
```

**Nguyên tắc bảo mật quan trọng:**
- **Hạ cấp**: Dễ — code Privileged tự ghi `nPRIV = 1` 
- **Nâng cấp**: CHỈ qua exception (SVC, ISR, Fault) → Handler mode → Privileged
- Bắt buộc `__ISB()` sau `__set_CONTROL()` để pipeline flush

### Code minh họa

```c
/* Hạ cấp — chuyển sang Unprivileged */
void MPU_SwitchToUser(void)
{
    __set_CONTROL(__get_CONTROL() | 0x01);  // nPRIV = 1
    __ISB();  // ⚠️ BẮT BUỘC: flush pipeline
    // Từ đây: mọi instruction chạy Unprivileged
    // Không thể tự nâng cấp lại!
}

/* Kiểm tra đang ở quyền nào */
if (__get_CONTROL() & 0x01) {
    /* Đang Unprivileged — KHÔNG truy cập được MPU registers */
} else {
    /* Đang Privileged — full access */
}
```

---

## 1.4 MSP vs PSP — "Hai sổ ghi chép"

### Tại sao cần 2 Stack Pointer?

```
    ┌──────────────────────────────────────────────────┐
    │                ARM Cortex-M CPU                  │
    │                                                  │
    │   MSP (Main Stack Pointer)                       │
    │   ├── Dùng sau reset, trong main()               │
    │   ├── Dùng trong Handler mode (ISR, SVC, Fault)  │
    │   └── FreeRTOS: kernel code dùng MSP             │
    │                                                  │
    │   PSP (Process Stack Pointer)                    │
    │   ├── Dùng trong Thread mode (tasks)             │
    │   ├── Mỗi task có stack riêng, PSP → stack đó   │
    │   └── Context switch: PendSV lưu/nạp PSP        │
    └──────────────────────────────────────────────────┘

    Lợi ích:
    → ISR dùng MSP, task dùng PSP → TÁCH BIỆT
    → Stack overflow trong task KHÔNG ảnh hưởng kernel
    → ISR + MPU protection → an toàn tuyệt đối
```

### Trực quan hoá stack trong FreeRTOS

```
  ┌─────────────────┐     ┌─────────────────┐
  │  Task A Stack    │     │  Task B Stack    │
  │  (PSP → đây)    │     │  (PSP lưu TCB)   │
  │                  │     │                  │
  │  R4-R11 (saved)  │     │  R4-R11 (saved)  │
  │  CONTROL (saved) │     │  CONTROL (saved) │
  │  ───────────     │     │  ───────────     │
  │  R0-R3,R12       │     │  R0-R3,R12       │
  │  LR, PC, xPSR   │     │  LR, PC, xPSR   │
  │  (HW auto-push)  │     │  (HW auto-push)  │
  └─────────────────┘     └─────────────────┘
         ▲                        
    PSP (active)           pxTopOfStack (TCB)
                           
  ◄─── FreeRTOS Scheduler quản lý ───►
```

---

## 1.5 Tóm tắt Phần 1

| Khái niệm | Mô tả | Vai trò trong MPU |
|-----------|--------|-------------------|
| **Thread Mode** | Code ứng dụng, RTOS tasks | Nơi QUAL/MTR tasks chạy |
| **Handler Mode** | ISR, SVC, Fault | Luôn Privileged → auto bypass MPU |
| **Privileged** | Full quyền hệ thống | MTR tasks, ISRs |
| **Unprivileged** | Bị MPU giới hạn | QUAL tasks (bảo vệ MTR RAM) |
| **CONTROL.nPRIV** | Bit chuyển đổi quyền | 0=Priv, 1=Unpriv |
| **MSP / PSP** | 2 Stack Pointer | Tách kernel stack vs task stack |

> **Key takeaway**: MPU kết hợp với Privileged/Unprivileged tạo thành **cơ chế bảo vệ phần cứng** — code Unprivileged KHÔNG THỂ truy cập vùng nhớ bị cấm, và KHÔNG THỂ tự nâng cấp quyền.

---

**Tiếp theo →** [[02_MPU_Fundamentals|Phần 2: MPU Fundamentals — Cách MPU hoạt động]]
