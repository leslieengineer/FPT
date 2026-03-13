# 📘 MPU Sharing — Mục lục chính

> **Chủ đề:** Memory Protection Unit (MPU) trên ARM Cortex-M  
> **Đối tượng:** Dev team các tầng — từ beginner đến có kinh nghiệm embedded  
> **Thời lượng dự kiến:** ~90 phút (bao gồm demo + Q&A)  
> **Board demo:** STM32F407 Discovery (Cortex-M4, PMSAv7)  
> **Dự án tham chiếu:** STM32 Cortex-M33 (PMSAv8) — Meter firmware

---

## Tổng quan nội dung

```mermaid
graph LR
    subgraph "Lý thuyết nền tảng"
        P1["Part 1<br/>Intro & Privilege"]
        P2["Part 2<br/>MPU Fundamentals"]
        P3["Part 3<br/>Exception & SVC"]
    end
    
    subgraph "Kỹ năng thực hành"
        P4["Part 4<br/>Memory & Linker"]
        P5["Part 5<br/>Fault Handling"]
    end
    
    subgraph "Áp dụng"
        P6["Part 6<br/>Project Application"]
        P7["Part 7<br/>Demo STM32F407"]
    end
    
    P1 --> P2 --> P3 --> P4 --> P5 --> P6 --> P7
    
    style P1 fill:#4488cc,color:white
    style P2 fill:#4488cc,color:white
    style P3 fill:#4488cc,color:white
    style P4 fill:#44aa44,color:white
    style P5 fill:#44aa44,color:white
    style P6 fill:#cc6644,color:white
    style P7 fill:#cc6644,color:white
```

---

## 📑 Danh sách bài

| # | Bài | Nội dung chính | Thời lượng |
|:-:|-----|----------------|:----------:|
| 1 | [[01_Giới_thiệu_và_ARM_Privilege\|Giới thiệu & ARM Privilege]] | Tại sao cần MPU, 2 chiều bảo vệ ARM (Mode × Privilege), CONTROL register, MSP/PSP | 10 phút |
| 2 | [[02_MPU_Fundamentals\|MPU Fundamentals]] | Kiến trúc MPU, PMSAv7 vs v8, Region, AP, PRIVDEFENA, MAIR, code config | 15 phút |
| 3 | [[03_Exception_SVC_ContextSwitch\|Exception, SVC & Context Switch]] | Exception model, SVC mechanism, JT_CALL macro, PendSV + CONTROL save/restore | 10 phút |
| 4 | [[04_Memory_Layout_Linker\|Memory Layout & Linker]] | Linker script, scatter file, section placement, symbols cho MPU, alignment | 10 phút |
| 5 | [[05_Fault_Handling\|Fault Handling]] | MemManage Fault, CFSR/MMFAR, debug technique, CrashReport, imprecise fault | 10 phút |
| 6 | [[06_Project_Application\|Project Application]] | JumpTable constraint, So sánh 3 Solution, Solution C architecture, migration path | 10 phút |
| 7 | [[07_Demo_STM32F407\|Demo STM32F407]] | 5 demo live: MPU region, Privilege switch, SVC gate, FreeRTOS integration, mở rộng | 20 phút |

**Tổng: ~85 phút** + Q&A

---

## 🎯 Learning Path

### Cho người mới bắt đầu
> Đọc: Part 1 → Part 2 → Part 7 (Demo 1, 2)

### Cho dev có kinh nghiệm Embedded
> Đọc: Part 2 → Part 3 → Part 5 → Part 7 (Demo 3, 4)

### Cho dev trong dự án (bắt buộc)
> Đọc tất cả, tập trung Part 6 + Part 7

---

## 🗂 Cấu trúc thư mục

```
Sharing/
├── README.md               ← Bạn đang ở đây
├── 01_Giới_thiệu_và_ARM_Privilege.md
├── 02_MPU_Fundamentals.md
├── 03_Exception_SVC_ContextSwitch.md
├── 04_Memory_Layout_Linker.md
├── 05_Fault_Handling.md
├── 06_Project_Application.md
└── 07_Demo_STM32F407.md
```

---

## 📚 Tài liệu tham chiếu

| Tài liệu | Vị trí | Mô tả |
|-----------|--------|--------|
| Knowledge Base | `../00_ARM_Privilege_Model/` → `../80_Practise/` | 9 folders kiến thức nền tảng |
| Solution.md | `../Solution.md` | Phân tích 3 giải pháp MPU cho dự án |
| confluence.md | `../confluence.md` | Tổng hợp các trao đổi nhóm |
| FPT-Window_Context.md | `../../FPT-Window_Context.md` | Context thảo luận MPU toàn diện |
| ARM Reference | ARM Cortex-M4 Generic User Guide | Chương MPU |
| STM32F4 Reference | RM0090 | STM32F405/407 Reference Manual |

---

## ⚡ Quick Reference

### AP (Access Permission) — PMSAv7 cheat sheet

| AP | Privileged | Unprivileged |
|:--:|:---:|:---:|
| 000 | No Access | No Access |
| 001 | **RW** | No Access |
| 010 | RW | **RO** |
| 011 | **RW** | **RW** |
| 101 | **RO** | No Access |
| 110 | **RO** | **RO** |

### CONTROL Register

| Bit | Tên | 0 | 1 |
|:---:|:---:|---|---|
| 0 | nPRIV | Privileged | **Unprivileged** |
| 1 | SPSEL | MSP | **PSP** |

### Key Registers (Debug)

| Register | Địa chỉ | Mô tả |
|----------|:--------:|--------|
| MPU_TYPE | 0xE000ED90 | Số regions (DREGION) |
| MPU_CTRL | 0xE000ED94 | ENABLE, PRIVDEFENA |
| MPU_RNR  | 0xE000ED98 | Region Number |
| MPU_RBAR | 0xE000ED9C | Region Base Address |
| MPU_RASR | 0xE000EDA0 | Region Attribute & Size |
| SCB_CFSR | 0xE000ED28 | Fault Status |
| SCB_MMFAR| 0xE000ED34 | MemManage Fault Address |

---

> **Câu hỏi / thắc mắc?** Liên hệ trực tiếp hoặc comment trong tài liệu.
