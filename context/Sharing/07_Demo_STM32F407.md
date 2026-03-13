# Phần 7: Demo trên STM32F407 — MPU trong thực tế

**← [[06_Project_Application|Phần 6: Áp dụng dự án]]** | **[[README|Mục lục chính]]**

---

## 7.0 Mục tiêu Demo

```
Board: STM32F407 Discovery (Cortex-M4, PMSAv7)
IDE:   STM32CubeIDE / Keil MDK
RTOS:  FreeRTOS (standard port)

Mục tiêu:
  Demo 1: MPU Basic — Bảo vệ vùng RAM, trigger MemManage Fault
  Demo 2: Privilege Switch — Chuyển đổi Priv/Unpriv, MPU enforce
  Demo 3: SVC Gate — Elevate/Demote qua SVC, truy cập có kiểm soát
  Demo 4: FreeRTOS Integration — Context switch giữ privilege per task
  Demo 5: Mở rộng — Ý tưởng ứng dụng MPU ngoài dự án

Thời lượng demo: ~20-25 phút
```

### Khác biệt STM32F407 vs Dự án (STM32 M33)

| Đặc điểm | STM32F407 (Demo) | Dự án (M33) |
|-----------|:---:|:---:|
| Core | Cortex-M4 | Cortex-M33 |
| MPU version | PMSAv7 | PMSAv8 |
| Region size | Power-of-2 | Base+Limit |
| Max regions | 8 | 8-16 |
| TrustZone | Không | Có |
| **Nguyên lý MPU** | **Giống nhau** ✅ | **Giống nhau** ✅ |
| **AP mechanism** | **Giống nhau** ✅ | **Giống nhau** ✅ |
| **Priv/Unpriv** | **Giống nhau** ✅ | **Giống nhau** ✅ |

> Khác nhau ở chi tiết cấu hình, **nguyên lý hoạt động hoàn toàn giống**.

---

## 7.1 Demo 1: MPU Basic Region — "Khóa cửa phòng"

### Mục tiêu

Cấu hình 1 MPU region bảo vệ buffer, trigger MemManage Fault khi ghi vào vùng Read-Only.

### Sơ đồ

```mermaid
graph LR
    subgraph "Demo 1 Flow"
        A["1. Cấu hình MPU<br/>Region 0: buffer<br/>Read-Only"] 
        --> B["2. Đọc buffer<br/>✅ OK"]
        --> C["3. Ghi vào buffer<br/>❌ MemManage Fault!"]
        --> D["4. Fault Handler<br/>hiện LED đỏ + UART log"]
    end
    
    style C fill:#ff4444,color:white
    style D fill:#ff8800,color:white
```

### Code

```c
/* ══════════════════════════════════════════════════════════
 *  Demo 1: MPU Basic Region trên STM32F407
 * ══════════════════════════════════════════════════════════ */

#include "stm32f4xx_hal.h"

/* Buffer cần bảo vệ — aligned theo power-of-2 (M4 yêu cầu) */
__attribute__((aligned(1024)))
uint32_t protected_buffer[256];  /* 1KB, aligned 1KB */

/* ── Fault Handler ───────────────────────────────────── */
volatile uint32_t fault_mmfar = 0;
volatile uint32_t fault_pc = 0;

void MemManage_Handler(void)
{
    fault_mmfar = SCB->MMFAR;
    fault_pc    = ((uint32_t *)__get_MSP())[6]; /* Simplified */
    
    /* Bật LED đỏ (PD14 trên Discovery) */
    HAL_GPIO_WritePin(GPIOD, GPIO_PIN_14, GPIO_PIN_SET);
    
    /* UART log */
    char buf[100];
    sprintf(buf, "MemManage! MMFAR=0x%08lX PC=0x%08lX\r\n", 
            fault_mmfar, fault_pc);
    HAL_UART_Transmit(&huart2, (uint8_t*)buf, strlen(buf), 100);
    
    while(1) { } /* Dừng để observe */
}

/* ── MPU Config ──────────────────────────────────────── */
void MPU_Config_Demo1(void)
{
    HAL_MPU_Disable();
    
    MPU_Region_InitTypeDef MPU_Init = {0};
    
    /* Region 0: protected_buffer — READ ONLY */
    MPU_Init.Enable           = MPU_REGION_ENABLE;
    MPU_Init.Number           = MPU_REGION_NUMBER0;
    MPU_Init.BaseAddress      = (uint32_t)protected_buffer;
    MPU_Init.Size             = MPU_REGION_SIZE_1KB;
    MPU_Init.AccessPermission = MPU_REGION_PRIV_RO;  /* Read-Only! */
    MPU_Init.IsBufferable     = MPU_ACCESS_NOT_BUFFERABLE;
    MPU_Init.IsCacheable      = MPU_ACCESS_CACHEABLE;
    MPU_Init.IsShareable      = MPU_ACCESS_NOT_SHAREABLE;
    MPU_Init.TypeExtField     = MPU_TEX_LEVEL0;
    MPU_Init.SubRegionDisable = 0x00;
    MPU_Init.DisableExec      = MPU_INSTRUCTION_ACCESS_DISABLE;
    
    HAL_MPU_ConfigRegion(&MPU_Init);
    
    /* Enable MemManage */
    SCB->SHCSR |= SCB_SHCSR_MEMFAULTENA_Msk;
    
    /* Enable MPU + PRIVDEFENA */
    HAL_MPU_Enable(MPU_PRIVILEGED_DEFAULT);
}

/* ── Main ────────────────────────────────────────────── */
int main(void)
{
    HAL_Init();
    SystemClock_Config();
    LED_Init();
    UART_Init();
    
    /* Ghi data trước khi bật MPU */
    protected_buffer[0] = 0xCAFEBABE;
    
    /* Bật MPU */
    MPU_Config_Demo1();
    
    /* Test 1: Đọc → OK (LED xanh) */
    uint32_t val = protected_buffer[0];
    if (val == 0xCAFEBABE) {
        HAL_GPIO_WritePin(GPIOD, GPIO_PIN_12, GPIO_PIN_SET); /* LED xanh */
        printf("Test 1 PASS: Read = 0x%08lX\r\n", val);
    }
    
    HAL_Delay(2000); /* Pause để quan sát LED xanh */
    
    /* Test 2: Ghi → FAULT! (LED đỏ) */
    printf("About to write to protected region...\r\n");
    protected_buffer[0] = 0xDEADDEAD;  /* ← MemManage Fault! */
    
    /* Không bao giờ chạy đến đây */
    printf("BUG: Should have faulted!\r\n");
    while(1) {}
}
```

### Kết quả mong đợi

```
UART Output:
  Test 1 PASS: Read = 0xCAFEBABE
  About to write to protected region...
  MemManage! MMFAR=0x20000400 PC=0x080012A4

LED:
  🟢 LED xanh sáng (đọc OK)
  → 2 giây →
  🔴 LED đỏ sáng (MemManage Fault!)
```

---

## 7.2 Demo 2: Privilege Switch — "Xuống hạng, lên hạng"

### Mục tiêu

Chuyển từ Privileged → Unprivileged, thấy MPU block Unprivileged access.

### Sơ đồ

```mermaid
sequenceDiagram
    participant Main as main() (Privileged)
    participant Unpriv as Unprivileged Code
    participant Fault as MemManage Handler
    
    Main->>Main: MPU Config: buffer = Priv RW / Unpriv NA
    Main->>Main: Write buffer ✅ (Privileged)
    Note over Main: 🟢 LED xanh
    
    Main->>Unpriv: __set_CONTROL(1) → Unprivileged!
    Note over Unpriv: CONTROL.nPRIV = 1
    
    Unpriv->>Unpriv: Write buffer ❌
    Unpriv->>Fault: MemManage Fault!
    Note over Fault: 🔴 LED đỏ + UART log
```

### Code

```c
/* ══════════════════════════════════════════════════════════
 *  Demo 2: Privilege Switch + MPU Enforcement
 * ══════════════════════════════════════════════════════════ */

void MPU_Config_Demo2(void)
{
    HAL_MPU_Disable();
    
    MPU_Region_InitTypeDef MPU_Init = {0};
    
    /* Region 0: buffer — Priv RW, Unpriv No Access */
    MPU_Init.Enable           = MPU_REGION_ENABLE;
    MPU_Init.Number           = MPU_REGION_NUMBER0;
    MPU_Init.BaseAddress      = (uint32_t)protected_buffer;
    MPU_Init.Size             = MPU_REGION_SIZE_1KB;
    MPU_Init.AccessPermission = MPU_REGION_PRIV_RW;  /* Priv RW, Unpriv NA */
    MPU_Init.DisableExec      = MPU_INSTRUCTION_ACCESS_DISABLE;
    MPU_Init.IsBufferable     = MPU_ACCESS_NOT_BUFFERABLE;
    MPU_Init.IsCacheable      = MPU_ACCESS_CACHEABLE;
    MPU_Init.IsShareable      = MPU_ACCESS_NOT_SHAREABLE;
    MPU_Init.TypeExtField     = MPU_TEX_LEVEL0;
    MPU_Init.SubRegionDisable = 0x00;
    
    HAL_MPU_ConfigRegion(&MPU_Init);
    
    SCB->SHCSR |= SCB_SHCSR_MEMFAULTENA_Msk;
    HAL_MPU_Enable(MPU_PRIVILEGED_DEFAULT);
}

void SwitchToUnprivileged(void)
{
    __set_CONTROL(__get_CONTROL() | 0x01);  /* nPRIV = 1 */
    __ISB();  /* Flush pipeline — BẮT BUỘC! */
}

int main(void)
{
    HAL_Init();
    SystemClock_Config();
    LED_Init(); UART_Init();
    
    MPU_Config_Demo2();
    
    /* ── Privileged: ghi OK ── */
    protected_buffer[0] = 0x11111111;
    printf("Privileged write OK: 0x%08lX\r\n", protected_buffer[0]);
    HAL_GPIO_WritePin(GPIOD, GPIO_PIN_12, GPIO_PIN_SET); /* LED xanh */
    HAL_Delay(2000);
    
    /* ── Chuyển sang Unprivileged ── */
    printf("Switching to Unprivileged...\r\n");
    printf("CONTROL before: 0x%lX\r\n", __get_CONTROL());
    SwitchToUnprivileged();
    printf("CONTROL after: 0x%lX (nPRIV=%ld)\r\n", 
           __get_CONTROL(), __get_CONTROL() & 1);
    
    HAL_GPIO_WritePin(GPIOD, GPIO_PIN_13, GPIO_PIN_SET); /* LED cam */
    HAL_Delay(1000);
    
    /* ── Unprivileged: ghi → FAULT! ── */
    printf("About to write (Unprivileged)...\r\n");
    protected_buffer[0] = 0x22222222;  /* ← MemManage Fault! */
    
    while(1) {}
}
```

### Kết quả mong đợi

```
UART:
  Privileged write OK: 0x11111111
  Switching to Unprivileged...
  CONTROL before: 0x0
  CONTROL after: 0x1 (nPRIV=1)
  About to write (Unprivileged)...
  MemManage! MMFAR=0x20000400 PC=0x080013B8

LED sequence:
  🟢 xanh (Priv write OK) → ⏳ 2s → 🟠 cam (Unpriv) → ⏳ 1s → 🔴 đỏ (FAULT!)
```

---

## 7.3 Demo 3: SVC Gate — "Xin phép vào phòng VIP"

### Mục tiêu

Implement SVC elevate/demote, cho phép Unprivileged code truy cập vùng bảo vệ **có kiểm soát**.

### Sơ đồ

```mermaid
graph TB
    A["🟡 Unprivileged<br/>CONTROL = 0x01"]
    B["SVC #1 → Elevate"]
    C["🟢 Privileged<br/>CONTROL = 0x00"]
    D["Ghi buffer ✅"]
    E["SVC #2 → Demote"]
    F["🟡 Unprivileged"]
    G["Ghi buffer ❌ FAULT!"]
    
    A --> B --> C --> D --> E --> F --> G
    
    style A fill:#ffaa00,color:black
    style C fill:#44bb44,color:white
    style F fill:#ffaa00,color:black
    style G fill:#ff4444,color:white
```

### Code

```c
/* ══════════════════════════════════════════════════════════
 *  Demo 3: SVC Gate — Elevate / Demote
 * ══════════════════════════════════════════════════════════ */

/* ── SVC inline functions ────────────────────────────── */
__attribute__((always_inline))
static inline void svc_elevate(void) {
    __asm volatile("SVC #1" ::: "memory");
}

__attribute__((always_inline))
static inline void svc_demote(void) {
    __asm volatile("SVC #2" ::: "memory");
}

/* ── SVC Handler (ASM trampoline) ────────────────────── */
__attribute__((naked))
void SVC_Handler(void)
{
    __asm volatile(
        "TST   LR, #0x04       \n"
        "ITE   EQ               \n"
        "MRSEQ R0, MSP          \n"
        "MRSNE R0, PSP          \n"
        "B     SVC_Handler_C    \n"
    );
}

void SVC_Handler_C(uint32_t *stack)
{
    uint8_t svc_num = ((uint8_t *)stack[6])[-2];
    
    switch (svc_num) {
        case 1: /* ELEVATE → Privileged */
            __set_CONTROL(__get_CONTROL() & ~0x01);
            __ISB();
            HAL_GPIO_WritePin(GPIOD, GPIO_PIN_12, GPIO_PIN_SET);  /* LED xanh */
            HAL_GPIO_WritePin(GPIOD, GPIO_PIN_13, GPIO_PIN_RESET);
            break;
            
        case 2: /* DEMOTE → Unprivileged */
            __set_CONTROL(__get_CONTROL() | 0x01);
            __ISB();
            HAL_GPIO_WritePin(GPIOD, GPIO_PIN_12, GPIO_PIN_RESET);
            HAL_GPIO_WritePin(GPIOD, GPIO_PIN_13, GPIO_PIN_SET);  /* LED cam */
            break;
            
        default:
            break;
    }
}

/* ── JT_CALL Macro ───────────────────────────────────── */
#define JT_CALL_VOID(func, ...) do {  \
    svc_elevate();                     \
    func(__VA_ARGS__);                 \
    svc_demote();                      \
} while(0)

/* ── Test functions (giả lập JumpTable) ──────────────── */
void ProtectedFunction_Write(uint32_t value) {
    protected_buffer[0] = value;  /* Cần Privileged */
}

uint32_t ProtectedFunction_Read(void) {
    return protected_buffer[0];   /* Cần Privileged */
}

/* ── Main ────────────────────────────────────────────── */
int main(void)
{
    HAL_Init(); SystemClock_Config();
    LED_Init(); UART_Init();
    MPU_Config_Demo2(); /* Dùng config từ Demo 2 */
    
    /* Ghi initial data */
    protected_buffer[0] = 0xAAAAAAAA;
    
    /* Chuyển sang Unprivileged */
    SwitchToUnprivileged();
    printf("Now Unprivileged (CONTROL=0x%lX)\r\n", __get_CONTROL());
    
    /* ── Test 1: SVC Elevate → Access → Demote ── */
    printf("Test 1: SVC gate...\r\n");
    svc_elevate();
    printf("  Elevated! CONTROL=0x%lX\r\n", __get_CONTROL());
    protected_buffer[0] = 0xBBBBBBBB;  /* OK: Privileged */
    printf("  Write OK: 0x%08lX\r\n", protected_buffer[0]);
    svc_demote();
    printf("  Demoted! CONTROL=0x%lX\r\n", __get_CONTROL());
    
    /* ── Test 2: JT_CALL Macro ── */
    printf("Test 2: JT_CALL macro...\r\n");
    JT_CALL_VOID(ProtectedFunction_Write, 0xCCCCCCCC);
    printf("  JT_CALL write done!\r\n");
    
    /* ── Test 3: Direct access → FAULT ── */
    printf("Test 3: Direct access (will fault)...\r\n");
    HAL_Delay(500);
    protected_buffer[0] = 0xDEADDEAD;  /* ← FAULT! */
    
    while(1) {}
}
```

### Kết quả mong đợi

```
UART:
  Now Unprivileged (CONTROL=0x1)
  Test 1: SVC gate...
    Elevated! CONTROL=0x0
    Write OK: 0xBBBBBBBB
    Demoted! CONTROL=0x1
  Test 2: JT_CALL macro...
    JT_CALL write done!
  Test 3: Direct access (will fault)...
  MemManage! MMFAR=0x20000400 PC=0x08001544

LED sequence:
  🟠 → 🟢 (elevate) → 🟠 (demote) → 🟢 (elevate) → 🟠 (demote) → 🔴 (FAULT!)
```

---

## 7.4 Demo 4: FreeRTOS + CONTROL Save/Restore

### Mục tiêu

2 tasks chạy xen kẽ — mỗi task giữ privilege level riêng qua context switch.

### Sơ đồ

```mermaid
sequenceDiagram
    participant Priv as 🟢 Task Privileged
    participant PendSV as 🔄 PendSV Handler
    participant Unpriv as 🟡 Task Unprivileged
    
    Priv->>Priv: CONTROL=0x02 (Priv+PSP)
    Priv->>Priv: Access buffer ✅
    
    Note over PendSV: Save CONTROL=0x02 (Task Priv)
    Priv->>PendSV: Context Switch
    Note over PendSV: Restore CONTROL=0x03 (Task Unpriv)
    PendSV->>Unpriv: Resume
    
    Unpriv->>Unpriv: CONTROL=0x03 (Unpriv+PSP)
    Unpriv->>Unpriv: Access via SVC ✅
    Unpriv--xUnpriv: Direct access ❌
    
    Note over PendSV: Save CONTROL=0x03 (Task Unpriv)
    Unpriv->>PendSV: Context Switch
    Note over PendSV: Restore CONTROL=0x02 (Task Priv)
    PendSV->>Priv: Resume
```

### Code (Task functions)

```c
/* ══════════════════════════════════════════════════════════
 *  Demo 4: FreeRTOS + CONTROL per-task
 * ══════════════════════════════════════════════════════════ */

/* ── Task Privileged ─────────────────────────────────── */
void Task_Privileged(void *p)
{
    /* Chạy Privileged mặc định — không cần demote */
    for (;;) {
        /* Truy cập buffer trực tiếp — OK */
        protected_buffer[0]++;
        
        printf("[PRIV] buffer=%lu CONTROL=0x%lX\r\n",
               protected_buffer[0], __get_CONTROL());
        
        HAL_GPIO_TogglePin(GPIOD, GPIO_PIN_12); /* LED xanh blink */
        vTaskDelay(pdMS_TO_TICKS(500));
    }
}

/* ── Task Unprivileged ───────────────────────────────── */
void Task_Unprivileged(void *p)
{
    /* Demote ngay đầu */
    __asm volatile("SVC #2");  /* svc_demote */
    
    for (;;) {
        /* Đọc qua SVC gate — OK */
        uint32_t val;
        svc_elevate();
        val = protected_buffer[0];
        svc_demote();
        
        printf("[UNPRIV] read=%lu CONTROL=0x%lX\r\n",
               val, __get_CONTROL());
        
        HAL_GPIO_TogglePin(GPIOD, GPIO_PIN_13); /* LED cam blink */
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}

/* ── Main ────────────────────────────────────────────── */
int main(void)
{
    HAL_Init(); SystemClock_Config();
    LED_Init(); UART_Init();
    MPU_Config_Demo2();
    
    xTaskCreate(Task_Privileged,   "PRIV",   256, NULL, 2, NULL);
    xTaskCreate(Task_Unprivileged, "UNPRIV", 256, NULL, 1, NULL);
    
    vTaskStartScheduler();
    while(1) {}
}
```

### PendSV Modification (trong port.c)

```asm
;; Thêm vào PendSV handler của FreeRTOS
;; Sau STMDB R0!, {R4-R11}:
    MRS     R3, CONTROL
    STMDB   R0!, {R3}

;; Trước LDMIA R0!, {R4-R11}:
    LDMIA   R0!, {R3}
    MSR     CONTROL, R3
    ISB
```

### SVC Handler (coexistence với FreeRTOS)

```c
void SVC_Handler_C(uint32_t *stack)
{
    uint8_t svc_num = ((uint8_t *)stack[6])[-2];
    
    switch (svc_num) {
        case 0:  /* FreeRTOS: vStartFirstTask */
            vPortSVCHandler_C(stack);  /* Redirect to FreeRTOS */
            break;
        case 1:  /* Elevate */
            __set_CONTROL(__get_CONTROL() & ~0x01);
            __ISB();
            break;
        case 2:  /* Demote */
            __set_CONTROL(__get_CONTROL() | 0x01);
            __ISB();
            break;
    }
}
```

### Kết quả mong đợi

```
UART (xen kẽ):
  [PRIV]   buffer=1  CONTROL=0x2
  [PRIV]   buffer=2  CONTROL=0x2
  [UNPRIV] read=2    CONTROL=0x3
  [PRIV]   buffer=3  CONTROL=0x2
  [PRIV]   buffer=4  CONTROL=0x2
  [UNPRIV] read=4    CONTROL=0x3
  ...

LED:
  🟢 blink mỗi 500ms (Privileged task)
  🟠 blink mỗi 1000ms (Unprivileged task)
  
Verification:
  ✅ PRIV task: CONTROL = 0x2 (Privileged + PSP)
  ✅ UNPRIV task: CONTROL = 0x3 (Unprivileged + PSP)
  ✅ Cả 2 tasks chạy xen kẽ, CONTROL đúng mỗi task
```

---

## 7.5 Demo 5: Mở rộng — MPU cho các mục đích khác

### Ý tưởng ứng dụng MPU ngoài dự án

```mermaid
mindmap
  root((MPU<br/>Mở rộng))
    Stack Overflow Detection
      Guard region dưới stack
      Overflow → FAULT ngay
      Thay thế software check
    Peripheral Isolation
      Task A: chỉ UART
      Task B: chỉ SPI
      Prevent peripheral conflict
    Code Integrity
      Flash region = RO + Execute
      RAM region = XN
      Chặn code injection
    DMA Buffer Protection
      DMA buffer = Device memory
      Prevent cache coherency bug
      Prevent CPU accidental overwrite
    Secure Boot
      Bootloader region = locked
      App cannot modify bootloader
    Debug & Testing
      Tạm lock vùng nhớ
      Detect wild pointer
      Regression test
```

### 5a. Stack Overflow Detection bằng MPU

```c
/* 
 * Đặt 1 guard region (32 bytes) ngay dưới task stack
 * Stack grow down → overflow = ghi vào guard → FAULT!
 */

#define STACK_GUARD_SIZE  32

__attribute__((aligned(32)))
uint8_t stack_guard[STACK_GUARD_SIZE];  /* Guard zone */

__attribute__((aligned(4)))
uint32_t task_stack[256];  /* Task stack ngay trên guard */

void MPU_SetStackGuard(void *guard_addr, uint32_t size)
{
    MPU_Region_InitTypeDef MPU_Init = {0};
    MPU_Init.Enable           = MPU_REGION_ENABLE;
    MPU_Init.Number           = MPU_REGION_NUMBER7; /* Dùng region cao */
    MPU_Init.BaseAddress      = (uint32_t)guard_addr;
    MPU_Init.Size             = MPU_REGION_SIZE_32B;
    MPU_Init.AccessPermission = MPU_REGION_NO_ACCESS; /* Cấm hoàn toàn */
    MPU_Init.DisableExec      = MPU_INSTRUCTION_ACCESS_DISABLE;
    HAL_MPU_ConfigRegion(&MPU_Init);
}

/* Kết quả:
   Stack grow down → chạm guard → MemManage Fault
   → Biết CHÍNH XÁC task nào overflow + khi nào
   → Tốt hơn FreeRTOS software check (detect later) */
```

### 5b. Peripheral Isolation

```c
/* Task UART chỉ access USART2, không access SPI */
/* Task SPI chỉ access SPI1, không access UART */

void MPU_Config_TaskUART(void)
{
    /* Region: Chỉ cho phép USART2 (0x40004400, 0x400 bytes) */
    MPU_Region_InitTypeDef MPU_Init = {0};
    MPU_Init.Enable           = MPU_REGION_ENABLE;
    MPU_Init.Number           = MPU_REGION_NUMBER2;
    MPU_Init.BaseAddress      = 0x40004400;
    MPU_Init.Size             = MPU_REGION_SIZE_1KB;
    MPU_Init.AccessPermission = MPU_REGION_FULL_ACCESS;
    MPU_Init.IsBufferable     = MPU_ACCESS_BUFFERABLE;
    /* ... */
    HAL_MPU_ConfigRegion(&MPU_Init);
    
    /* Các peripheral khác → PRIVDEFENA = Priv only
       Unprivileged UART task → chỉ access USART2 */
}
```

### 5c. Execute Never (XN) — Chặn Code Injection

```c
/* RAM region với XN = 1 → Cấm execute code từ RAM */
/* → Hacker không thể inject code vào RAM và execute */

MPU_Init.BaseAddress      = 0x20000000;
MPU_Init.Size             = MPU_REGION_SIZE_128KB;
MPU_Init.AccessPermission = MPU_REGION_FULL_ACCESS;
MPU_Init.DisableExec      = MPU_INSTRUCTION_ACCESS_DISABLE; /* XN! */

/* Nếu có ROP/buffer overflow exploit cố nhảy vào RAM
   → MemManage Fault → bảo vệ phần mềm */
```

---

## 7.6 Tổng kết Demo

### Bảng tổng kết các Demo

| Demo | Kiến thức | Điểm chính | Thời gian |
|------|-----------|-----------|:---------:|
| Demo 1 | MPU Region | Cấu hình region, trigger Fault | 5 phút |
| Demo 2 | Privilege Switch | Priv/Unpriv, MPU enforce | 5 phút |
| Demo 3 | SVC Gate | Elevate/Demote, JT_CALL | 5 phút |
| Demo 4 | FreeRTOS Integration | CONTROL per-task, context switch | 5 phút |
| Demo 5 | Mở rộng | Stack guard, peripheral isolation, XN | 5 phút |

### LED Summary (STM32F407 Discovery)

| LED | GPIO | Demo | Ý nghĩa |
|-----|------|------|---------|
| 🟢 Xanh lá | PD12 | 1,2,3,4 | Privileged / OK |
| 🟠 Cam | PD13 | 2,3,4 | Unprivileged |
| 🔴 Đỏ | PD14 | 1,2,3 | MemManage Fault! |
| 🔵 Xanh dương | PD15 | 4 | Context switch indicator |

---

## 7.7 Checklist chuẩn bị Demo

```
Hardware:
  □ STM32F407 Discovery board
  □ USB cable (ST-Link)
  □ UART-USB adapter (nếu dùng UART2)
  □ Terminal software (PuTTY / Tera Term)

Software:
  □ STM32CubeIDE (hoặc Keil MDK)
  □ STM32CubeMX project với FreeRTOS
  □ Code các Demo (compile + flash trước)

Chuẩn bị:
  □ Flash Demo 1-4 vào board trước buổi sharing
  □ Test mỗi Demo chạy đúng
  □ Chuẩn bị UART terminal sẵn
  □ Backup project (phòng trường hợp)
```

---

**← [[06_Project_Application|Phần 6: Áp dụng dự án]]** | **[[README|Mục lục chính ↑]]**
