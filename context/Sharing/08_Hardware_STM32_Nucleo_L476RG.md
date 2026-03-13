# Phần 8: Phần cứng Board ST-Nucleo-L476RG

**← [[07_Demo_STM32F407|Phần 7: Demo STM32F407]]** | **[[README|Mục lục chính]]**

---

## 8.0 Tổng quan Board

```
┌─────────────────────────────────────────────────────────────────┐
│                  NUCLEO-L476RG — Tổng quan                      │
│                                                                 │
│  MCU:    STM32L476RGT6 (Cortex-M4F, 80 MHz)                    │
│  Flash:  1 MB                                                   │
│  RAM:    128 KB SRAM  (SRAM1 96 KB + SRAM2 32 KB)              │
│  Form:   Nucleo-64 (compatible Arduino UNO + ST Morpho)         │
│  Debug:  ST-LINK/V2-1 on-board (SWD + Virtual COM Port)        │
│  Power:  USB / VIN / 5V / 3.3V                                 │
└─────────────────────────────────────────────────────────────────┘
```

> Board Nucleo-L476RG thuộc **dòng Nucleo-64** của ST — tiêu chuẩn phát triển nhanh, debug tích hợp, tương thích Arduino Shield.

---

## 8.1 Sơ đồ khối Board

```
                    ┌──────────────────────────────────────────────┐
                    │               NUCLEO-L476RG                  │
                    │                                              │
   USB Micro-B ────►│  ┌──────────────┐    SWD    ┌────────────┐  │
   (ST-LINK)        │  │  ST-LINK/V2-1│◄──────────►│STM32L476RG│  │
                    │  │  (STM32F103) │            │  (Target)  │  │
   Virtual COM ◄────│  │              │  UART (PA2/│            │  │
   (UART bridge)    │  └──────┬───────┘  PA3 bridge)            │  │
                    │         │                    │            │  │
                    │         │ 5V power           │  GPIO      │  │◄──► Arduino CN5/CN6/CN8/CN9
                    │         ▼                    │  I2C       │  │◄──► St Morpho CN7/CN10
                    │  ┌─────────────┐             │  SPI       │  │
                    │  │  Power Mgr  │             │  UART      │  │
                    │  │ USB/VIN/5V  │◄────────────│  ADC/DAC   │  │
                    │  └─────────────┘  3.3V VREG  │  Timer     │  │
                    │                              └──────┬─────┘  │
                    │  LD2 (Green LED) ◄─── PA5           │        │
                    │  B1  (Blue BTN)  ───► PC13          │        │
                    │                              ┌──────▼─────┐  │
                    │                              │  Crystal   │  │
                    │                              │  HSE 8 MHz │  │
                    └──────────────────────────────────────────────┘
```

---

## 8.2 MCU STM32L476RGT6 — Chi tiết

### Thông số tổng hợp

| Thông số | Giá trị |
|----------|---------|
| Core | ARM Cortex-M4F (FPU tích hợp) |
| Tốc độ tối đa | **80 MHz** |
| Flash | **1 MB** (dual-bank, có thể RWW) |
| SRAM1 | **96 KB** (0x2000_0000) |
| SRAM2 | **32 KB** (0x1000_0000) — có parity |
| Backup SRAM | Không |
| EEPROM emulated | Dùng Flash |
| Điện áp Vcc | 1.71 V – 3.6 V |
| Gói IC | LQFP64 |

### Kiến trúc bộ nhớ Cortex-M4F

```
Địa chỉ (hex)     Vùng nhớ
─────────────────────────────────────────────────────
0xFFFF_FFFF  ┐
             │  Vendor-specific (STM32 periph)
0xE000_0000  ┘
             ┌  Cortex-M4 Private (SCS, SysTick, NVIC, MPU...)
0xE000_0000  ┘
0x6000_0000 – 0xDFFF_FFFF  (không dùng trên L476)
0x4000_0000 – 0x5FFF_FFFF  AHB/APB Peripherals
0x2001_0000 – 0x2001_7FFF  SRAM2 (32 KB) — parity ECC
0x2000_0000 – 0x2001_7FFF  SRAM1 (96 KB)
0x1000_0000 – 0x1000_7FFF  SRAM2 alias (CCM-like)
0x0800_0000 – 0x080F_FFFF  Flash (1 MB — 512 pages × 2 KB)
0x0000_0000              Boot alias (Flash / SRAM tùy BOOT pin)
```

> **Điểm quan trọng:** SRAM2 có **parity correction** — thích hợp lưu dữ liệu quan trọng (key, calibration data).

---

## 8.3 Sơ đồ Clock

```
LSE 32.768 kHz ──────────────────────────────► RTC / LPTIM
                                               LCD Controller

HSE 8 MHz (từ ST-LINK) ──┐
                          ├──► PLL ──► SYSCLK (max 80 MHz)
MSI (100 kHz – 48 MHz) ──┘       │
                                  ├──► AHB  (HCLK, max 80 MHz)
HSI 16 MHz ───────────────────────┤    ├── APB1 (max 80 MHz)
                                  │    └── APB2 (max 80 MHz)
LSI 32 kHz ───────────────────────►  IWDG / RTC

PLL cũng cấp:
  PLLQ ──► USB FS (48 MHz support qua MSI hoặc PLLQ)
  PLLP ──► SAI (clock âm thanh)
```

> Với **HSE = 8 MHz** trên Nucleo → cấu hình PLL: M=1, N=20, R=2 → SYSCLK = 80 MHz.

---

## 8.4 Bản đồ ngoại vi (Peripheral Map)

### AHB1 Bus

| Ngoại vi | Base Addr | Ghi chú |
|----------|-----------|---------|
| DMA1 | 0x4002_0000 | 7 channels |
| DMA2 | 0x4002_0400 | 7 channels |
| RCC | 0x4002_1000 | Reset & Clock Control |
| Flash IF | 0x4002_2000 | Flash control |
| CRC | 0x4002_3000 | Hardware CRC |
| TSC | 0x4002_4000 | Touch Sense Controller |
| GPIOA–H | 0x4800_0000 – 0x4800_1C00 | GPIO ports |

### APB1 Bus

| Ngoại vi | Base Addr | Ghi chú |
|----------|-----------|---------|
| TIM2–7 | 0x4000_0000 – | General Purpose Timers |
| TIM12–14 | 0x4000_1800 – | |
| RTC | 0x4000_2800 | Real Time Clock |
| WWDG | 0x4000_2C00 | |
| IWDG | 0x4000_3000 | |
| SPI2 / SPI3 | 0x4000_3800 / 0x4000_3C00 | |
| USART2–3 | 0x4000_4400 / 0x4000_4800 | |
| UART4–5 | 0x4000_4C00 / 0x4000_5000 | |
| I2C1–3 | 0x4000_5400 – | |
| CAN1 | 0x4000_6400 | |
| PWR | 0x4000_7000 | Power control |
| DAC1 | 0x4000_7400 | 12-bit DAC x2 |
| LPTIM1 | 0x4000_7C00 | |

### APB2 Bus

| Ngoại vi | Base Addr | Ghi chú |
|----------|-----------|---------|
| SYSCFG | 0x4001_0000 | System config |
| EXTI | 0x4001_0400 | External interrupt |
| TIM1 / TIM8 | 0x4001_2C00 / 0x4001_3400 | Advanced PWM |
| SPI1 | 0x4001_3000 | |
| USART1 | 0x4001_3800 | |
| TIM15–17 | 0x4001_4000 – | |
| SAI1 / SAI2 | 0x4001_5400 / 0x4001_5800 | Serial Audio |
| DFSDM | 0x4001_6000 | Digital Filter |
| ADC | 0x5004_0000 | 12-bit ADC × 3 (max 5.33 Msps) |

---

## 8.5 GPIO & Pinout Nucleo-64

### Arduino-Compatible Headers

```
    CN6 (Analog)                    CN5 (Digital)
    ─────────────                   ──────────────
    A0  → PC0   (ADC1_IN1)         D0  → PA3  (USART2_RX)
    A1  → PC1   (ADC1_IN2)         D1  → PA2  (USART2_TX)
    A2  → PC2   (ADC1_IN3 / SPI)   D2  → PA10
    A3  → PC3   (ADC1_IN4)         D3  → PB3  (TIM2_CH2 / PWM)
    A4  → PC4   (ADC1_IN13)        D4  → PB5
    A5  → PC5   (ADC1_IN14)        D5  → PB4  (TIM3_CH1 / PWM)
                                   D6  → PB10 (TIM2_CH3 / PWM)
    CN9 (Digital continued)        D7  → PA8
    ─────────────────────          D8  → PA9
    D8  → PA9                      D9  → PC7  (TIM3_CH2 / PWM)
    D9  → PC7                      D10 → PB6  (SPI1_CS / TIM4_CH1)
    D10 → PB6                      D11 → PA7  (SPI1_MOSI)
    D11 → PA7                      D12 → PA6  (SPI1_MISO)
    D12 → PA6                      D13 → PA5  (SPI1_SCK / LD2)
    D13 → PA5 ← LD2 (LED xanh)    D14 → PB9  (I2C1_SDA)
    D14 → PB9                      D15 → PB8  (I2C1_SCL)
    D15 → PB8
```

### ST Morpho Connector (CN7 & CN10) — Mở rộng đầy đủ

CN7 và CN10 cấp **toàn bộ** chân GPIO của MCU, bao gồm:

```
CN7 (trái, 38 pins):          CN10 (phải, 38 pins):
─────────────────────         ──────────────────────
PC10, PC11, PC12              PB8, PB9 (I2C1)
PD2                           AVDD, VREF+
VDD, 5V, 3.3V, GND            PA0–PA1 (USART4/TIM2)
PA13, PA14 (SWD)              PA4 (DAC1_OUT1)
PH0, PH1 (HSE crystal)        PC0–PC5 (ADC)
...                           PE0–PE15 (LCD)
```

---

## 8.6 Thành phần trên Board

### Sơ đồ vật lý

```
    ┌─────────────────────────────────────────────────────┐
    │                 TOP VIEW (simplified)               │
    │                                                     │
    │  [CN3 JTAG/SWD]  [SB18 MCO]   [U1 STM32F103]      │
    │  (5-pin)                       (ST-LINK MCU)        │
    │                                                     │
    │  ────────────────────────────────────────────────── │
    │                  [ST-LINK section]                  │
    │  ········Jumper JP1 (NRST) ·········                │
    │  [PWR LED (LD3 red)]  [ST-LINK LED (LD1 green/red)]│
    │  ────────────────────────────────────────────────── │
    │                 [Target MCU section]                │
    │                                                     │
    │  [CN7 Morpho L]                    [CN10 Morpho R] │
    │                                                     │
    │           ┌─────────────────┐                       │
    │           │   STM32L476RGT6 │                       │
    │           │    (LQFP64)     │                       │
    │           └─────────────────┘                       │
    │                                                     │
    │  [LD2 green — PA5]     [B1 blue btn — PC13]         │
    │                                                     │
    │  [CN6 Arduino A]                [CN5 Arduino D]    │
    │  [CN9 Arduino D ext]            [CN8 Arduino Power]│
    │   ─────────────────────────────────────────────    │
    │  [USB Micro CN1  ]  [VIN CN13]  [5V pin]           │
    └─────────────────────────────────────────────────────┘
```

### Danh sách linh kiện chính

| Ký hiệu | Loại | Mô tả |
|---------|------|-------|
| U1 | IC | STM32F103CBT6 — ST-LINK MCU |
| U2 | IC | STM32L476RGT6 — Target MCU chính |
| U3 | IC | MB1136 power circuit |
| LD1 | LED đỏ/xanh lá | Trạng thái ST-LINK (nhấp nháy khi debug) |
| LD2 | LED xanh lá | User LED — nối PA5 |
| LD3 | LED đỏ | Power indicator (3.3 V OK) |
| B1 | Nút nhấn xanh | User button — nối PC13 (pull-up nội) |
| B2 | Nút nhấn đen | NRST — Reset target MCU |
| X2 | Crystal | HSE 8 MHz (dùng cho clock chính) |
| X3 | Crystal | LSE 32.768 kHz (cho RTC) |
| JP1 | Jumper | Tách NRST giữa ST-LINK và target |
| JP5 | Jumper | IDD — đo dòng tiêu thụ target (mặc định nối) |

---

## 8.7 Nguồn điện

### Các nguồn cấp điện

```mermaid
graph TD
    USB["USB Micro-B (5V)"] --> STLINK["ST-LINK MCU (STM32F103)"]
    USB --> REG["LDO Regulator → 3.3 V"]
    VIN["VIN pin (7-12V)"] --> REG
    EXT5V["5V pin trực tiếp"] --> REG

    REG --> TARGET["STM32L476 (Vdd = 3.3 V)"]
    REG --> ARD_3V3["Arduino 3.3V header"]

    style USB fill:#0066cc,color:white
    style TARGET fill:#44aa44,color:white
    style REG fill:#888888,color:white
```

| Nguồn vào | Mức điện áp | Ghi chú |
|-----------|------------|---------|
| USB CN1 | 5 V | Cấp qua ST-LINK, phổ biến nhất |
| VIN CN13 | 7 – 12 V | Qua LDO on-board |
| E5V header | 5 V | Bỏ qua LDO của board |
| 3.3V header | 3.3 V | Cấp trực tiếp cho target |

> **Đo dòng tiêu thụ:** Tháo jumper **JP5** và nối ampe kế vào → đo chính xác dòng của target STM32L476.

### Chế độ tiêu thụ thấp (Low Power) — Điểm nổi bật L476

```
Run mode (80 MHz, Vdd=3.3V) : ~10  mA
Run mode (4 MHz, Vdd=1.8V)  : ~1.5 mA
Sleep mode                  : ~600 µA
Low-power sleep             : ~80  µA
Stop 1 mode                 : ~6   µA
Stop 2 mode (SRAM2 retain)  : ~2.5 µA
Standby mode                : ~500 nA
Shutdown mode               : ~30  nA  ← cực thấp!
```

> L476 là MCU **ultra-low-power** — thích hợp thiết bị IoT pin coin-cell.

---

## 8.8 ST-LINK/V2-1 — Debugger On-Board

### Chức năng

```
ST-LINK/V2-1 (trên board) cung cấp:
  ✅ SWD Debug (Serial Wire Debug) với Target
  ✅ SWD với PC qua USB (drag-and-drop flash)
  ✅ Virtual COM Port (UART) — Bridge PA2/PA3 của L476
  ✅ USB Mass Storage (kéo thả .bin để flash)
  ✅ GPIO reset/boot control
```

### Kết nối SWD

```
ST-LINK MCU (STM32F103)          Target (STM32L476)
────────────────────────         ────────────────────
SWDCLK ─────────────────────────► PA14 (SWCLK)
SWDIO  ◄────────────────────────► PA13 (SWDIO)
NRST   ─────────────────────────► NRST
GND    ─────────────────────────  GND
VDD    ─────────────────────────  3.3 V sense

(Jumper SB2 cho phép tách SWD để debug external board)
```

### Virtual COM Port

```c
// Mặc định USART2 được route qua ST-LINK → PC
// PA2 = USART2_TX → ST-LINK → PC (Virtual COM Port)
// PA3 = USART2_RX → ST-LINK → PC

// Trong main.c (HAL):
huart2.Instance        = USART2;
huart2.Init.BaudRate   = 115200;
huart2.Init.WordLength = UART_WORDLENGTH_8B;
huart2.Init.StopBits   = UART_STOPBITS_1;
huart2.Init.Parity     = UART_PARITY_NONE;
```

---

## 8.9 MPU trên STM32L476 — Thông số kỹ thuật

### Kiến trúc MPU (PMSAv7 — Cortex-M4)

```
┌──────────────────────────────────────────────────────────────┐
│                 MPU trên STM32L476 (M4 PMSAv7)              │
│                                                              │
│  Số Region tối đa:  8                                        │
│  Kích thước Region: Power-of-2, từ 32 B đến 4 GB            │
│  Sub-region:        Chia 8 sub-regions (1/8 region mỗi SR)  │
│  PRIVDEFENA:        Có (Region 0-7 + default priv access)   │
│  Hỗ trợ TrustZone: KHÔNG (Cortex-M4, không phải M33)       │
│                                                              │
│  Registers:                                                  │
│    MPU_TYPE    0xE000_ED90  — số region, unified/split       │
│    MPU_CTRL    0xE000_ED94  — ENABLE, HFNMIENA, PRIVDEFENA  │
│    MPU_RNR     0xE000_ED98  — Region number select           │
│    MPU_RBAR    0xE000_ED9C  — Region Base Address            │
│    MPU_RASR    0xE000_EDA0  — Region Attr & Size             │
└──────────────────────────────────────────────────────────────┘
```

### Bảng Access Permission (AP bits)

| AP[2:0] | Privileged | Unprivileged | Mô tả |
|:-------:|:----------:|:------------:|-------|
| 000 | No access | No access | Fully protected |
| 001 | R/W | No access | Priv only |
| 010 | R/W | Read-only | Unpriv đọc được |
| 011 | R/W | R/W | Full access |
| 100 | (reserved) | — | — |
| 101 | Read-only | No access | Priv read-only |
| 110 | Read-only | Read-only | Both read-only |
| 111 | Read-only | Read-only | Same as 110 |

### Cấu hình mẫu region Flash (Read-Only)

```c
/* Bảo vệ Flash 1 MB: Read/Execute, No Write */
MPU->RNR  = 0;                              // Region 0
MPU->RBAR = 0x08000000;                     // Flash base
MPU->RASR = (0b110 << 24)   |              // AP = Priv RO / Unpriv RO
            (0b000 << 19)   |              // TEX = 0
            (1 << 18)       |              // S = Shareable
            (1 << 17)       |              // C = Cacheable
            (0 << 16)       |              // B = 0
            (0b00000 << 8)  |              // SRD = 0 (all sub-regions ON)
            (19 << 1)       |              // SIZE = 19 → 2^(19+1) = 1 MB
            (1 << 0);                      // ENABLE
```

---

## 8.10 FreeRTOS & Peripheral trên Board Demo

### FreeRTOS config tham khảo cho L476

```c
// FreeRTOSConfig.h — các giá trị quan trọng cho L476 80 MHz

#define configCPU_CLOCK_HZ           ( 80000000UL )
#define configTICK_RATE_HZ           ( 1000 )       // 1 ms tick
#define configMAX_PRIORITIES         ( 7 )
#define configMINIMAL_STACK_SIZE     ( 128 )          // words
#define configTOTAL_HEAP_SIZE        ( 30 * 1024 )    // 30 KB của SRAM1

// Cortex-M4 port settings:
#define configPRIO_BITS              4               // 4 priority bits
#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY  5
#define configKERNEL_INTERRUPT_PRIORITY   255         // lowest

// MPU support:
#define configENABLE_MPU             1               // nếu dùng FreeRTOS MPU port
```

### Phân vùng bộ nhớ điển hình trong dự án

```
┌────────────────────────────────────────────────────────────┐
│                Memory Layout — Nucleo-L476RG               │
│                                                            │
│  FLASH (0x0800_0000 – 0x080F_FFFF, 1 MB)                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Vector Table (1 page = 2 KB)                        │  │
│  │  Bootloader / MPU setup code                         │  │
│  │  Kernel (FreeRTOS) + HAL Drivers                     │  │
│  │  APP Code (tasks, modules)                           │  │
│  │  const data / strings (read-only)                    │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                            │
│  SRAM1 (0x2000_0000 – 0x2001_7FFF, 96 KB)                 │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  .data (initialized globals)                         │  │
│  │  .bss  (uninitialized globals, zero-filled)          │  │
│  │  FreeRTOS Heap (configTOTAL_HEAP_SIZE)               │  │
│  │  Task Stacks (MSP kernel, PSP per task)              │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                            │
│  SRAM2 (0x1000_0000 – 0x1000_7FFF, 32 KB / parity)        │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Sensitive data (calibration, keys, flags)           │  │
│  │  MPU-protected region (AP=001: Priv RW, Unpriv NO)   │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────┘
```

---

## 8.11 So sánh nhanh L476 vs L432 vs F407 vs F103

| Thông số | L476RG | L432KC | F407VG | F103RB |
|----------|:------:|:------:|:------:|:------:|
| Core | M4F | M4F | M4F | M3 |
| Freq (MHz) | 80 | 80 | 168 | 72 |
| Flash (KB) | 1024 | 256 | 1024 | 128 |
| SRAM (KB) | 128 | 64 | 192 | 20 |
| FPU | ✅ | ✅ | ✅ | ❌ |
| MPU regions | 8 | 8 | 8 | 8 |
| TrustZone | ❌ | ❌ | ❌ | ❌ |
| Ultra LP | ✅✅ | ✅✅ | ❌ | ❌ |
| USB FS | ✅ | ✅ | ✅ OTG | ❌ |
| Package | LQFP64 | UFQFPN32 | LQFP100 | LQFP64 |
| Nucleo board | L476RG | L432KC | (Discovery) | F103RB |

---

## 8.12 Tài liệu tham khảo

| Tài liệu | Mô tả |
|----------|-------|
| [RM0351](https://www.st.com/resource/en/reference_manual/rm0351-stm32l47xxx-stm32l48xxx-stm32l49xxx-and-stm32l4axxx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf) | Reference Manual STM32L47x/L48x (1500+ trang) |
| [DS10198](https://www.st.com/resource/en/datasheet/stm32l476rg.pdf) | Datasheet STM32L476xx |
| [UM1724](https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf) | User Manual Nucleo-64 (MB1136) |
| [PM0214](https://www.st.com/resource/en/programming_manual/pm0214-stm32-cortexm4-mcus-and-mpus-programming-manual-stmicroelectronics.pdf) | Programming Manual Cortex-M4 (MPU, SVC, SysTick) |
| [ARM DDI0403E](https://developer.arm.com/documentation/ddi0403/latest) | ARM v7-M Architecture Reference Manual |

---

*← [[07_Demo_STM32F407|Phần 7: Demo STM32F407]]* | *[[README|Mục lục chính]]* | *Cập nhật: 2026-03-05*
