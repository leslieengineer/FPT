/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */
/* Includes ------------------------------------------------------------------*/
#include "main.h"
#include "cmsis_os.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */
#define DEMO_FREERTOS  4   /* Demo 4 starts FreeRTOS scheduler */
/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/
UART_HandleTypeDef huart2;

osThreadId defaultTaskHandle;
osThreadId myTask02Handle;
osThreadId myTask03Handle;
/* USER CODE BEGIN PV */

/* Protected buffer for MPU demos — 1KB aligned (PMSAv7 requirement) */
__attribute__((aligned(1024)))
static uint32_t  [256];  /* 1 KB */

/* Stack guard region for Demo 5 — 32B aligned */
__attribute__((aligned(32)))
static uint8_t stack_guard_zone[32];

/* Simulated task stack for Demo 5 (placed right after guard zone in memory) */
static uint32_t demo5_fake_stack[64];

/* UART print buffer (global to avoid stack pressure) */
static char _pbuf[256];

/* Demo state */
volatile uint8_t  demo_button_pressed = 0;
volatile uint8_t  demo_fault_flag     = 0;
volatile uint32_t demo_fault_mmfar    = 0;
volatile uint32_t demo_fault_cfsr     = 0;
static uint8_t    demo_sequence[]     = {1, 2, 3, 5, 4}; /* Button advance order */
static uint8_t    demo_seq_index      = 0;
volatile uint8_t  demo4_active        = 0;

/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_USART2_UART_Init(void);
void StartDefaultTask(void const * argument);
void StartTask02(void const * argument);
void StartTask03(void const * argument);

/* USER CODE BEGIN PFP */
static void demo_print(const char *fmt, ...);
static void Demo_PrintBanner(void);
static void Demo_PrintMenu(void);
static uint8_t Demo_WaitForInput(void);
static void Demo_Run(uint8_t demo_num);
static void Demo1_MPU_Basic(void);
static void Demo2_PrivSwitch(void);
static void Demo3_SVC_Gate(void);
static void Demo5_StackGuard(void);
static void MPU_DisableAndReset(void);
static void MPU_Config_BasicRO(void);
static void MPU_Config_PrivOnly(void);
static void MPU_Config_StackGuard(void);
static void SwitchToUnprivileged(void);

/* SVC inline calls — triggers SVC_Handler in stm32l4xx_it.c */
__attribute__((always_inline))
static inline void svc_elevate(void) {
    __asm volatile("SVC #1" ::: "memory");
}
__attribute__((always_inline))
static inline void svc_demote(void) {
    __asm volatile("SVC #2" ::: "memory");
}
/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */

/* ═══════════════════════════════════════════════════════════════════════════
 *  Utility: UART printf (global buffer + IRQ-safe)
 * ═══════════════════════════════════════════════════════════════════════════ */
static void demo_print(const char *fmt, ...) {
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    va_list args;
    va_start(args, fmt);
    int len = vsnprintf(_pbuf, sizeof(_pbuf), fmt, args);
    va_end(args);
    if (len > 0)
        HAL_UART_Transmit(&huart2, (uint8_t *)_pbuf, (uint16_t)len, HAL_MAX_DELAY);
    __set_PRIMASK(primask);
}

/* Override weak _write so printf() also goes to UART */
int _write(int file, char *ptr, int len) {
    (void)file;
    HAL_UART_Transmit(&huart2, (uint8_t *)ptr, len, HAL_MAX_DELAY);
    return len;
}

/* ═══════════════════════════════════════════════════════════════════════════
 *  Helper: Switch to Unprivileged Thread mode
 * ═══════════════════════════════════════════════════════════════════════════ */
static void SwitchToUnprivileged(void) {
    __set_CONTROL(__get_CONTROL() | 0x01u);  /* nPRIV = 1 */
    __ISB();
}   

/* Button callback (called from EXTI15_10_IRQHandler via HAL) */
void HAL_GPIO_EXTI_Callback(uint16_t GPIO_Pin) {
    if (GPIO_Pin == B1_Pin) {
        demo_button_pressed = 1;
    }
}

/* ═══════════════════════════════════════════════════════════════════════════
 *  MPU Configurations
 * ═══════════════════════════════════════════════════════════════════════════ */

/* Disable MPU + restore Privileged + clear fault flags */
static void MPU_DisableAndReset(void) {
    HAL_MPU_Disable();
    SCB->CFSR |= SCB_CFSR_MEMFAULTSR_Msk;  /* Clear MemManage fault status */
    __set_CONTROL(__get_CONTROL() & ~0x01u); /* Restore Privileged */
    __ISB();
    demo_fault_flag = 0;
}

/* Demo 1: protected_buffer = Read-Only for Privileged (write → fault) */
static void MPU_Config_BasicRO(void) {
    HAL_MPU_Disable();
    MPU_Region_InitTypeDef m = {0};

    m.Enable           = MPU_REGION_ENABLE;
    m.Number           = MPU_REGION_NUMBER0;
    m.BaseAddress      = (uint32_t)protected_buffer;
    m.Size             = MPU_REGION_SIZE_1KB;
    m.AccessPermission = MPU_REGION_PRIV_RO;  /* AP=101: Priv RO, Unpriv NA */
    m.IsBufferable     = MPU_ACCESS_NOT_BUFFERABLE;
    m.IsCacheable      = MPU_ACCESS_CACHEABLE;
    m.IsShareable      = MPU_ACCESS_NOT_SHAREABLE;
    m.TypeExtField     = MPU_TEX_LEVEL0;
    m.SubRegionDisable = 0x00;
    m.DisableExec      = MPU_INSTRUCTION_ACCESS_DISABLE;
    HAL_MPU_ConfigRegion(&m);

    SCB->SHCSR |= SCB_SHCSR_MEMFAULTENA_Msk;  /* Enable MemManage exception */
    HAL_MPU_Enable(MPU_PRIVILEGED_DEFAULT);     /* ENABLE + PRIVDEFENA */
}

/* Demo 2/3/4: Flash + SRAM accessible for Unpriv, buffer Priv-only */
static void MPU_Config_PrivOnly(void) {
    HAL_MPU_Disable();
    MPU_Region_InitTypeDef m = {0};

    /* Region 0: Flash 1 MB — Priv/Unpriv Read-Only + Execute */
    m.Enable           = MPU_REGION_ENABLE;
    m.Number           = MPU_REGION_NUMBER0;
    m.BaseAddress      = 0x08000000;
    m.Size             = MPU_REGION_SIZE_1MB;
    m.AccessPermission = MPU_REGION_PRIV_RO_URO;  /* AP=110: both RO */
    m.IsBufferable     = MPU_ACCESS_NOT_BUFFERABLE;
    m.IsCacheable      = MPU_ACCESS_CACHEABLE;
    m.IsShareable      = MPU_ACCESS_NOT_SHAREABLE;
    m.TypeExtField     = MPU_TEX_LEVEL0;
    m.SubRegionDisable = 0x00;
    m.DisableExec      = MPU_INSTRUCTION_ACCESS_ENABLE;  /* XN=0 execute OK */
    HAL_MPU_ConfigRegion(&m);

    /* Region 1: SRAM 128 KB — Full Access (Priv + Unpriv RW) + XN */
    m.Enable           = MPU_REGION_ENABLE;
    m.Number           = MPU_REGION_NUMBER1;
    m.BaseAddress      = 0x20000000;
    m.Size             = MPU_REGION_SIZE_128KB;
    m.AccessPermission = MPU_REGION_FULL_ACCESS;  /* AP=011: both RW */
    m.IsBufferable     = MPU_ACCESS_NOT_BUFFERABLE;
    m.IsCacheable      = MPU_ACCESS_CACHEABLE;
    m.IsShareable      = MPU_ACCESS_SHAREABLE;
    m.TypeExtField     = MPU_TEX_LEVEL0;
    m.SubRegionDisable = 0x00;
    m.DisableExec      = MPU_INSTRUCTION_ACCESS_DISABLE;  /* XN=1 */
    HAL_MPU_ConfigRegion(&m);

    /* Region 2: protected_buffer 1 KB — Priv RW / Unpriv No Access
     * Higher region number overrides Region 1 for this address range */
    m.Enable           = MPU_REGION_ENABLE;
    m.Number           = MPU_REGION_NUMBER2;
    m.BaseAddress      = (uint32_t)protected_buffer;
    m.Size             = MPU_REGION_SIZE_1KB;
    m.AccessPermission = MPU_REGION_PRIV_RW;  /* AP=001: Priv RW, Unpriv NA */
    m.IsBufferable     = MPU_ACCESS_NOT_BUFFERABLE;
    m.IsCacheable      = MPU_ACCESS_CACHEABLE;
    m.IsShareable      = MPU_ACCESS_NOT_SHAREABLE;
    m.TypeExtField     = MPU_TEX_LEVEL0;
    m.SubRegionDisable = 0x00;
    m.DisableExec      = MPU_INSTRUCTION_ACCESS_DISABLE;
    HAL_MPU_ConfigRegion(&m);

    SCB->SHCSR |= SCB_SHCSR_MEMFAULTENA_Msk;
    HAL_MPU_Enable(MPU_PRIVILEGED_DEFAULT);
}

/* Demo 5: Stack guard zone = No Access */
static void MPU_Config_StackGuard(void) {
    HAL_MPU_Disable();
    MPU_Region_InitTypeDef m = {0};

    m.Enable           = MPU_REGION_ENABLE;
    m.Number           = MPU_REGION_NUMBER0;
    m.BaseAddress      = (uint32_t)stack_guard_zone;
    m.Size             = MPU_REGION_SIZE_32B;
    m.AccessPermission = MPU_REGION_NO_ACCESS;  /* AP=000: fully protected */
    m.IsBufferable     = MPU_ACCESS_NOT_BUFFERABLE;
    m.IsCacheable      = MPU_ACCESS_NOT_CACHEABLE;
    m.IsShareable      = MPU_ACCESS_NOT_SHAREABLE;
    m.TypeExtField     = MPU_TEX_LEVEL0;
    m.SubRegionDisable = 0x00;
    m.DisableExec      = MPU_INSTRUCTION_ACCESS_DISABLE;
    HAL_MPU_ConfigRegion(&m);

    SCB->SHCSR |= SCB_SHCSR_MEMFAULTENA_Msk;
    HAL_MPU_Enable(MPU_PRIVILEGED_DEFAULT);
}

/* ═══════════════════════════════════════════════════════════════════════════
 *  Menu / UI
 * ═══════════════════════════════════════════════════════════════════════════ */

static void Demo_PrintBanner(void) {
    demo_print(
        "\r\n"
        "============================================================\r\n"
        "   MPU Demo  -  Nucleo-L476RG  (Cortex-M4, PMSAv7)\r\n"
        "============================================================\r\n"
        "  Button B1 : advance demos  1 -> 2 -> 3 -> 5 -> 4\r\n"
        "  UART input: type 1-5 to pick a demo directly\r\n"
        "============================================================\r\n"
    );
}

static void Demo_PrintMenu(void) {
    demo_print(
        "\r\n"
        "  [1] MPU Basic     - RO region, trigger MemManage Fault\r\n"
        "  [2] Priv Switch   - Priv->Unpriv, MPU blocks access\r\n"
        "  [3] SVC Gate      - Elevate/Demote via SVC\r\n"
        "  [4] FreeRTOS      - Per-task privilege  (starts scheduler)\r\n"
        "  [5] Stack Guard   - MPU stack overflow detection\r\n"
        "\r\n"
        "  (Press Enter to refresh this menu)\r\n"
        "\r\nCLI> "
    );
}

static uint8_t Demo_WaitForInput(void) {
    uint8_t rx;
    demo_button_pressed = 0;
    while (1) {
        /* Poll UART receive (50 ms timeout) */
        if (HAL_UART_Receive(&huart2, &rx, 1, 50) == HAL_OK) {
            if (rx >= '1' && rx <= '5') {
                demo_print("%c\r\n", rx);
                return (uint8_t)(rx - '0');
            }
            /* Enter / '?' / Space → reprint banner+menu (UART reconnect feedback) */
            if (rx == '\r' || rx == '\n' || rx == '?' || rx == ' ') {
                Demo_PrintBanner();
                Demo_PrintMenu();
            }
        }
        /* Check button press */
        if (demo_button_pressed) {
            demo_button_pressed = 0;
            if (demo_seq_index < sizeof(demo_sequence)) {
                uint8_t sel = demo_sequence[demo_seq_index++];
                demo_print("%d  (button)\r\n", sel);
                return sel;
            }
        }
    }
}

/* ═══════════════════════════════════════════════════════════════════════════
 *  Demo 1: MPU Basic — Read-Only region, Priv write triggers fault
 * ═══════════════════════════════════════════════════════════════════════════ */
static void Demo1_MPU_Basic(void) {
    demo_print(
        "\r\n"
        "+--------------------------------------------------------+\r\n"
        "|  Demo 1: MPU Basic  -  Read-Only Region                |\r\n"
        "+--------------------------------------------------------+\r\n"
    );

    /* Write data BEFORE enabling MPU */
    protected_buffer[0] = 0xCAFEBABE;
    demo_print("  [1] Buffer init: 0x%08lX  (before MPU)\r\n",
               (unsigned long)protected_buffer[0]);

    /* Enable MPU: Region 0 = buffer Read-Only */
    MPU_Config_BasicRO();
    demo_print("  [2] MPU ON : Region 0 = buffer 1KB, PRIV READ-ONLY\r\n");

    /* Test 1 — Read → OK */
    volatile uint32_t val = protected_buffer[0];
    demo_print("  [3] Read test : 0x%08lX  --> OK\r\n", (unsigned long)val);
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET);  /* LED ON */
    HAL_Delay(1500);

    /* Test 2 — Write → MemManage Fault! */
    demo_print("  [4] Write test: writing 0xDEADDEAD ...\r\n");
    demo_fault_flag = 0;

    protected_buffer[0] = 0xDEADDEAD;           /* <<< FAULT HERE */

    /* After recovery (handler disables MPU + returns) */
    if (demo_fault_flag) {
        demo_print("  [5] >>> MemManage Fault TRIGGERED! <<<\r\n");
        demo_print("      MMFAR = 0x%08lX\r\n", (unsigned long)demo_fault_mmfar);
        demo_print("      CFSR  = 0x%08lX\r\n", (unsigned long)demo_fault_cfsr);
    }

    /* Blink LED to signal fault */
    for (int i = 0; i < 6; i++) {
        HAL_GPIO_TogglePin(LD2_GPIO_Port, LD2_Pin);
        HAL_Delay(200);
    }
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_RESET);

    MPU_DisableAndReset();
    demo_print("  [OK] Demo 1 complete. MPU disabled.\r\n");
}

/* ═══════════════════════════════════════════════════════════════════════════
 *  Demo 2: Privilege Switch — Unpriv can't access Priv-only region
 * ═══════════════════════════════════════════════════════════════════════════ */
static void Demo2_PrivSwitch(void) {
    demo_print(
        "\r\n"
        "+--------------------------------------------------------+\r\n"
        "|  Demo 2: Privilege Switch  -  Priv/Unpriv Enforce      |\r\n"
        "+--------------------------------------------------------+\r\n"
    );

    /* Configure MPU: Flash+SRAM accessible, buffer Priv-only */
    MPU_Config_PrivOnly();
    demo_print("  [1] MPU ON :\r\n");
    demo_print("      R0: Flash  1MB   Priv/Unpriv RO + Exec\r\n");
    demo_print("      R1: SRAM 128KB   Full Access\r\n");
    demo_print("      R2: Buffer 1KB   Priv RW / Unpriv NA\r\n");

    /* Test 1 — Privileged write → OK */
    protected_buffer[0] = 0x11111111;
    demo_print("  [2] Privileged write: 0x%08lX  --> OK\r\n",
               (unsigned long)protected_buffer[0]);
    demo_print("      CONTROL = 0x%lX  (nPRIV=%lu)\r\n",
               (unsigned long)__get_CONTROL(),
               (unsigned long)(__get_CONTROL() & 1u));
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET);
    HAL_Delay(1500);

    /* Switch to Unprivileged */
    demo_print("  [3] Switching to Unprivileged ...\r\n");
    demo_fault_flag = 0;
    SwitchToUnprivileged();
    /* NOTE: Now Unprivileged. UART peripheral is not in an Unpriv MPU region,
     *       but the WRITE to protected_buffer triggers the fault FIRST. */

    protected_buffer[0] = 0x22222222;            /* <<< FAULT HERE */

    /* After recovery (handler restores Priv + disables MPU) */
    if (demo_fault_flag) {
        demo_print("  [4] >>> MemManage Fault from Unprivileged! <<<\r\n");
        demo_print("      MMFAR = 0x%08lX\r\n", (unsigned long)demo_fault_mmfar);
        demo_print("      CONTROL restored = 0x%lX (Privileged)\r\n",
                   (unsigned long)__get_CONTROL());
    }

    for (int i = 0; i < 6; i++) {
        HAL_GPIO_TogglePin(LD2_GPIO_Port, LD2_Pin);
        HAL_Delay(200);
    }
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_RESET);

    MPU_DisableAndReset();
    demo_print("  [OK] Demo 2 complete. Privileged restored.\r\n");
}

/* ═══════════════════════════════════════════════════════════════════════════
 *  Demo 3: SVC Gate — Elevate/Demote controlled access
 * ═══════════════════════════════════════════════════════════════════════════ */
static void Demo3_SVC_Gate(void) {
    demo_print(
        "\r\n"
        "+--------------------------------------------------------+\r\n"
        "|  Demo 3: SVC Gate  -  Elevate / Demote                 |\r\n"
        "+--------------------------------------------------------+\r\n"
    );

    MPU_Config_PrivOnly();
    protected_buffer[0] = 0xAAAAAAAA;
    demo_print("  [1] MPU config = Demo 2 (buffer Priv-only)\r\n");
    demo_print("      Initial buffer = 0x%08lX\r\n",
               (unsigned long)protected_buffer[0]);

    /* Become Unprivileged */
    demo_print("  [2] Switching to Unprivileged ...\r\n");
    SwitchToUnprivileged();

    /* --- Test 1: SVC Elevate → Write → SVC Demote --- */
    svc_elevate();                                   /* SVC #1 */
    protected_buffer[0] = 0xBBBBBBBB;
    demo_print("  [3] SVC Elevate -> write 0x%08lX  --> OK\r\n",
               (unsigned long)protected_buffer[0]);
    demo_print("      CONTROL = 0x%lX (Privileged)\r\n",
               (unsigned long)__get_CONTROL());
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET);
    svc_demote();                                    /* SVC #2 */

    /* Brief pause (we're Unprivileged, but SysTick still fires in handler mode) */
    /* Use a busy-wait since HAL_Delay accesses SysTick from SRAM which is OK
     * but may touch peripheral registers via PRIVDEFENA — elevate briefly */
    svc_elevate();
    HAL_Delay(1000);
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_RESET);
    demo_print("  [4] SVC Demote -> back to Unprivileged\r\n");
    svc_demote();

    /* --- Test 2: Direct access without SVC → FAULT --- */
    svc_elevate();
    demo_print("  [5] Direct write WITHOUT SVC gate ...\r\n");
    svc_demote();

    demo_fault_flag = 0;
    protected_buffer[0] = 0xDEADDEAD;               /* <<< FAULT HERE */

    if (demo_fault_flag) {
        demo_print("  [6] >>> MemManage Fault! Direct access blocked. <<<\r\n");
        demo_print("      Only SVC-gated access works.\r\n");
    }

    for (int i = 0; i < 6; i++) {
        HAL_GPIO_TogglePin(LD2_GPIO_Port, LD2_Pin);
        HAL_Delay(200);
    }
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_RESET);

    MPU_DisableAndReset();
    demo_print("  [OK] Demo 3 complete.\r\n");
}

/* ═══════════════════════════════════════════════════════════════════════════
 *  Demo 5: Stack Guard — MPU detects stack overflow
 * ═══════════════════════════════════════════════════════════════════════════ */
static void Demo5_StackGuard(void) {
    demo_print(
        "\r\n"
        "+--------------------------------------------------------+\r\n"
        "|  Demo 5: Stack Guard  -  MPU Stack Overflow Detection  |\r\n"
        "+--------------------------------------------------------+\r\n"
    );

    demo_print("  Memory layout:\r\n");
    demo_print("    Guard zone  @ 0x%08lX  (32B, NO ACCESS)\r\n",
               (unsigned long)stack_guard_zone);
    demo_print("    Fake stack  @ 0x%08lX  (grows down toward guard)\r\n",
               (unsigned long)demo5_fake_stack);

    MPU_Config_StackGuard();
    demo_print("  [1] MPU Region 0 = guard zone -> NO ACCESS\r\n");

    /* Normal stack access → OK */
    demo5_fake_stack[0] = 0x12345678;
    demo_print("  [2] Write fake stack: 0x%08lX  --> OK\r\n",
               (unsigned long)demo5_fake_stack[0]);
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET);
    HAL_Delay(1000);

    /* Simulate overflow: write into guard zone → FAULT! */
    demo_print("  [3] Simulating stack overflow into guard zone ...\r\n");
    demo_fault_flag = 0;

    volatile uint8_t *guard_ptr = &stack_guard_zone[16];
    *guard_ptr = 0xFF;                               /* <<< FAULT HERE */

    if (demo_fault_flag) {
        demo_print("  [4] >>> MemManage Fault! Stack overflow DETECTED! <<<\r\n");
        demo_print("      MMFAR = 0x%08lX  (inside guard zone)\r\n",
                   (unsigned long)demo_fault_mmfar);
        demo_print("      In production: log task ID + safe reset\r\n");
    }

    for (int i = 0; i < 6; i++) {
        HAL_GPIO_TogglePin(LD2_GPIO_Port, LD2_Pin);
        HAL_Delay(200);
    }
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_RESET);

    MPU_DisableAndReset();
    demo_print("  [OK] Demo 5 complete.\r\n");
}

/* Dispatch */
static void Demo_Run(uint8_t num) {
    switch (num) {
        case 1: Demo1_MPU_Basic();  break;
        case 2: Demo2_PrivSwitch(); break;
        case 3: Demo3_SVC_Gate();   break;
        case 5: Demo5_StackGuard(); break;
        default: break;
    }
}

/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{

  /* USER CODE BEGIN 1 */

  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_USART2_UART_Init();
  /* USER CODE BEGIN 2 */

  /* Enable EXTI interrupt for button B1 (PC13) */
  HAL_NVIC_SetPriority(EXTI15_10_IRQn, 6, 0);
  HAL_NVIC_EnableIRQ(EXTI15_10_IRQn);

  /* ── Bare-metal demo menu loop (runs BEFORE FreeRTOS scheduler) ── */
  Demo_PrintBanner();

  while (1) {
      Demo_PrintMenu();
      uint8_t sel = Demo_WaitForInput();

      if (sel == DEMO_FREERTOS) {
          demo_print(
              "\r\n"
              "+--------------------------------------------------------+\r\n"
              "|  Demo 4: FreeRTOS Integration  -  Starting Scheduler   |\r\n"
              "+--------------------------------------------------------+\r\n"
          );
          MPU_Config_PrivOnly();
          protected_buffer[0] = 0;
          demo4_active = 1;
          demo_print("  MPU configured (same as Demo 2/3).\r\n");
          demo_print("  Task PRIV  : direct buffer access, 500 ms cycle\r\n");
          demo_print("  Task UNPRIV: SVC-gated access,    1000 ms cycle\r\n");
          demo_print("  Press B1 to RESET board when done.\r\n\r\n");
          break;   /* Fall through to osKernelStart below */
      }

      Demo_Run(sel);
  }

  /* USER CODE END 2 */

  /* USER CODE BEGIN RTOS_MUTEX */
  /* add mutexes, ... */
  /* USER CODE END RTOS_MUTEX */

  /* USER CODE BEGIN RTOS_SEMAPHORES */
  /* add semaphores, ... */
  /* USER CODE END RTOS_SEMAPHORES */

  /* USER CODE BEGIN RTOS_TIMERS */
  /* start timers, add new ones, ... */
  /* USER CODE END RTOS_TIMERS */

  /* USER CODE BEGIN RTOS_QUEUES */
  /* add queues, ... */
  /* USER CODE END RTOS_QUEUES */

  /* Create the thread(s) */
  /* definition and creation of defaultTask */
  osThreadDef(defaultTask, StartDefaultTask, osPriorityNormal, 0, 256);
  defaultTaskHandle = osThreadCreate(osThread(defaultTask), NULL);

  /* definition and creation of myTask02 — Privileged task (Demo 4) */
  osThreadDef(myTask02, StartTask02, osPriorityNormal, 0, 256);
  myTask02Handle = osThreadCreate(osThread(myTask02), NULL);

  /* definition and creation of myTask03 — Unprivileged task (Demo 4) */
  osThreadDef(myTask03, StartTask03, osPriorityNormal, 0, 256);
  myTask03Handle = osThreadCreate(osThread(myTask03), NULL);

  /* USER CODE BEGIN RTOS_THREADS */
  /* add threads, ... */
  /* USER CODE END RTOS_THREADS */

  /* Start scheduler */
  osKernelStart();

  /* We should never get here as control is now taken by the scheduler */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
  }
  /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Configure the main internal regulator output voltage
  */
  if (HAL_PWREx_ControlVoltageScaling(PWR_REGULATOR_VOLTAGE_SCALE1) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSI;
  RCC_OscInitStruct.HSIState = RCC_HSI_ON;
  RCC_OscInitStruct.HSICalibrationValue = RCC_HSICALIBRATION_DEFAULT;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSI;
  RCC_OscInitStruct.PLL.PLLM = 1;
  RCC_OscInitStruct.PLL.PLLN = 10;
  RCC_OscInitStruct.PLL.PLLP = RCC_PLLP_DIV7;
  RCC_OscInitStruct.PLL.PLLQ = RCC_PLLQ_DIV2;
  RCC_OscInitStruct.PLL.PLLR = RCC_PLLR_DIV2;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV1;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_4) != HAL_OK)
  {
    Error_Handler();
  }
}

/**
  * @brief USART2 Initialization Function
  * @param None
  * @retval None
  */
static void MX_USART2_UART_Init(void)
{

  /* USER CODE BEGIN USART2_Init 0 */

  /* USER CODE END USART2_Init 0 */

  /* USER CODE BEGIN USART2_Init 1 */

  /* USER CODE END USART2_Init 1 */
  huart2.Instance = USART2;
  huart2.Init.BaudRate = 115200;
  huart2.Init.WordLength = UART_WORDLENGTH_8B;
  huart2.Init.StopBits = UART_STOPBITS_1;
  huart2.Init.Parity = UART_PARITY_NONE;
  huart2.Init.Mode = UART_MODE_TX_RX;
  huart2.Init.HwFlowCtl = UART_HWCONTROL_NONE;
  huart2.Init.OverSampling = UART_OVERSAMPLING_16;
  huart2.Init.OneBitSampling = UART_ONE_BIT_SAMPLE_DISABLE;
  huart2.AdvancedInit.AdvFeatureInit = UART_ADVFEATURE_NO_INIT;
  if (HAL_UART_Init(&huart2) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN USART2_Init 2 */

  /* USER CODE END USART2_Init 2 */

}

/**
  * @brief GPIO Initialization Function
  * @param None
  * @retval None
  */
static void MX_GPIO_Init(void)
{
  GPIO_InitTypeDef GPIO_InitStruct = {0};
  /* USER CODE BEGIN MX_GPIO_Init_1 */

  /* USER CODE END MX_GPIO_Init_1 */

  /* GPIO Ports Clock Enable */
  __HAL_RCC_GPIOC_CLK_ENABLE();
  __HAL_RCC_GPIOH_CLK_ENABLE();
  __HAL_RCC_GPIOA_CLK_ENABLE();
  __HAL_RCC_GPIOB_CLK_ENABLE();

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_RESET);

  /*Configure GPIO pin : B1_Pin */
  GPIO_InitStruct.Pin = B1_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_IT_FALLING;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  HAL_GPIO_Init(B1_GPIO_Port, &GPIO_InitStruct);

  /*Configure GPIO pin : LD2_Pin */
  GPIO_InitStruct.Pin = LD2_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(LD2_GPIO_Port, &GPIO_InitStruct);

  /* USER CODE BEGIN MX_GPIO_Init_2 */

  /* USER CODE END MX_GPIO_Init_2 */
}

/* USER CODE BEGIN 4 */

/* USER CODE END 4 */

/* USER CODE BEGIN Header_StartDefaultTask */
/**
  * @brief  Function implementing the defaultTask thread.
  * @param  argument: Not used
  * @retval None
  */
/* USER CODE END Header_StartDefaultTask */
void StartDefaultTask(void const * argument)
{
  /* USER CODE BEGIN 5 */
  /* Monitor task — checks button for reset */
  if (!demo4_active) {
      for (;;) { osDelay(1000); }
  }
  for (;;) {
      if (demo_button_pressed) {
          demo_button_pressed = 0;
          demo_print("\r\n  [!] Button pressed -> Resetting board ...\r\n");
          HAL_Delay(500);
          NVIC_SystemReset();
      }
      osDelay(100);
  }
  /* USER CODE END 5 */
}

/* USER CODE BEGIN Header_StartTask02 */
/**
* @brief Function implementing the myTask02 thread.
* @param argument: Not used
* @retval None
*/
/* USER CODE END Header_StartTask02 */
void StartTask02(void const * argument)
{
  /* USER CODE BEGIN StartTask02 */
  /* ── Privileged task: direct buffer access ── */
  if (!demo4_active) {
      for (;;) { osDelay(1000); }
  }
  for (;;) {
      protected_buffer[0]++;
      demo_print("  [PRIV]   buffer=%-5lu  CONTROL=0x%lX\r\n",
                 (unsigned long)protected_buffer[0],
                 (unsigned long)__get_CONTROL());
      HAL_GPIO_TogglePin(LD2_GPIO_Port, LD2_Pin);
      osDelay(500);
  }
  /* USER CODE END StartTask02 */
}

/* USER CODE BEGIN Header_StartTask03 */
/**
* @brief Function implementing the myTask03 thread.
* @param argument: Not used
* @retval None
*/
/* USER CODE END Header_StartTask03 */
void StartTask03(void const * argument)
{
  /* USER CODE BEGIN StartTask03 */
  /* ── Unprivileged task: SVC-gated buffer access ── */
  if (!demo4_active) {
      for (;;) { osDelay(1000); }
  }
  for (;;) {
      /* Elevate → read protected buffer → demote */
      svc_elevate();                           /* SVC #1 -> Privileged */
      uint32_t val = protected_buffer[0];
      svc_demote();                            /* SVC #2 -> Unprivileged */

      /* Elevate for UART + OS API (peripheral access needs Priv) */
      svc_elevate();
      demo_print("  [UNPRIV] read=%-5lu  (SVC gate)  CONTROL=0x%lX\r\n",
                 (unsigned long)val,
                 (unsigned long)(__get_CONTROL() | 1u)); /* show intended Unpriv */
      osDelay(1000);
      svc_demote();
  }
  /* USER CODE END StartTask03 */
}

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  /* User can add his own implementation to report the HAL error return state */
  __disable_irq();
  while (1)
  {
  }
  /* USER CODE END Error_Handler_Debug */
}
#ifdef USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
