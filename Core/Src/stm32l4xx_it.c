/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file    stm32l4xx_it.c
  * @brief   Interrupt Service Routines.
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
#include "stm32l4xx_it.h"
#include "FreeRTOS.h"
#include "task.h"
/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include <stdint.h>
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN TD */

/* USER CODE END TD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */

/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/
/* USER CODE BEGIN PV */

/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
/* USER CODE BEGIN PFP */

/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */

/* Shared fault state (defined in main.c) */
extern volatile uint8_t  demo_fault_flag;
extern volatile uint32_t demo_fault_mmfar;
extern volatile uint32_t demo_fault_cfsr;

/* FreeRTOS SVC handler (defined in port.c when #define is removed) */
extern void vPortSVCHandler(void);

/* USER CODE END 0 */

/* External variables --------------------------------------------------------*/

/* USER CODE BEGIN EV */

/* USER CODE END EV */

/******************************************************************************/
/*           Cortex-M4 Processor Interruption and Exception Handlers          */
/******************************************************************************/
/**
  * @brief This function handles Non maskable interrupt.
  */
void NMI_Handler(void)
{
  /* USER CODE BEGIN NonMaskableInt_IRQn 0 */

  /* USER CODE END NonMaskableInt_IRQn 0 */
  /* USER CODE BEGIN NonMaskableInt_IRQn 1 */
   while (1)
  {
  }
  /* USER CODE END NonMaskableInt_IRQn 1 */
}

/**
  * @brief This function handles Hard fault interrupt.
  */
void HardFault_Handler(void)
{
  /* USER CODE BEGIN HardFault_IRQn 0 */

  /* USER CODE END HardFault_IRQn 0 */
  while (1)
  {
    /* USER CODE BEGIN W1_HardFault_IRQn 0 */
    /* USER CODE END W1_HardFault_IRQn 0 */
  }
}

/**
  * @brief This function handles Memory management fault.
  *        RECOVERABLE: logs fault info, disables MPU, restores Privileged,
  *        clears fault status, and returns.  The faulting instruction
  *        re-executes successfully (MPU is now off).
  */
void MemManage_Handler(void)
{
  /* USER CODE BEGIN MemoryManagement_IRQn 0 */

  /* Record fault information */
  demo_fault_mmfar = SCB->MMFAR;
  demo_fault_cfsr  = SCB->CFSR;
  demo_fault_flag  = 1;

  /* Disable MPU so the faulting instruction can re-execute safely */
  MPU->CTRL = 0;         /* Disable MPU */
  __DSB();
  __ISB();

  /* Restore Privileged mode (clear nPRIV).  In Handler mode nPRIV is
   * irrelevant, but the value persists → Thread mode will be Privileged
   * after exception return. */
  __set_CONTROL(__get_CONTROL() & ~0x01u);
  __ISB();

  /* Clear all MemManage fault status bits */
  SCB->CFSR |= SCB_CFSR_MEMFAULTSR_Msk;

  /* Return → faulting instruction re-executes with MPU off */

  /* USER CODE END MemoryManagement_IRQn 0 */
}

/**
  * @brief This function handles Prefetch fault, memory access fault.
  */
void BusFault_Handler(void)
{
  /* USER CODE BEGIN BusFault_IRQn 0 */

  /* USER CODE END BusFault_IRQn 0 */
  while (1)
  {
    /* USER CODE BEGIN W1_BusFault_IRQn 0 */
    /* USER CODE END W1_BusFault_IRQn 0 */
  }
}

/**
  * @brief This function handles Undefined instruction or illegal state.
  */
void UsageFault_Handler(void)
{
  /* USER CODE BEGIN UsageFault_IRQn 0 */

  /* USER CODE END UsageFault_IRQn 0 */
  while (1)
  {
    /* USER CODE BEGIN W1_UsageFault_IRQn 0 */
    /* USER CODE END W1_UsageFault_IRQn 0 */
  }
}

/**
  * @brief This function handles Debug monitor.
  */
void DebugMon_Handler(void)
{
  /* USER CODE BEGIN DebugMonitor_IRQn 0 */

  /* USER CODE END DebugMonitor_IRQn 0 */
  /* USER CODE BEGIN DebugMonitor_IRQn 1 */

  /* USER CODE END DebugMonitor_IRQn 1 */
}

/**
  * @brief This function handles System tick timer.
  */
void SysTick_Handler(void)
{
  /* USER CODE BEGIN SysTick_IRQn 0 */

  /* USER CODE END SysTick_IRQn 0 */
  HAL_IncTick();
#if (INCLUDE_xTaskGetSchedulerState == 1 )
  if (xTaskGetSchedulerState() != taskSCHEDULER_NOT_STARTED)
  {
#endif /* INCLUDE_xTaskGetSchedulerState */
  xPortSysTickHandler();
#if (INCLUDE_xTaskGetSchedulerState == 1 )
  }
#endif /* INCLUDE_xTaskGetSchedulerState */
  /* USER CODE BEGIN SysTick_IRQn 1 */

  /* USER CODE END SysTick_IRQn 1 */
}

/******************************************************************************/
/* STM32L4xx Peripheral Interrupt Handlers                                    */
/* Add here the Interrupt Handlers for the used peripherals.                  */
/* For the available peripheral interrupt handler names,                      */
/* please refer to the startup file (startup_stm32l4xx.s).                    */
/******************************************************************************/

/* USER CODE BEGIN 1 */

/* ═══════════════════════════════════════════════════════════════════════
 *  Custom SVC_Handler — dispatches FreeRTOS SVC#0 vs custom SVC#1/#2
 *
 *  SVC#0 : FreeRTOS vPortStartFirstTask (called once at scheduler start)
 *  SVC#1 : Elevate to Privileged  (CONTROL.nPRIV = 0)
 *  SVC#2 : Demote  to Unprivileged (CONTROL.nPRIV = 1)
 * ═══════════════════════════════════════════════════════════════════════ */

/* C-level handler for SVC#1 / SVC#2 (called from the naked trampoline) */
void SVC_Handler_C(uint32_t *svc_stack)
{
    /* SVC number is the immediate in the SVC instruction, located at
     * the address (stacked_PC - 2) as a single byte (Thumb encoding). */
    uint8_t svc_num = ((uint8_t *)svc_stack[6])[-2];

    switch (svc_num) {
        case 1:  /* ELEVATE → Privileged */
            __set_CONTROL(__get_CONTROL() & ~0x01u);
            __ISB();
            break;
        case 2:  /* DEMOTE  → Unprivileged */
            __set_CONTROL(__get_CONTROL() | 0x01u);
            __ISB();
            break;
        default:
            break;
    }
    /* Return from this C function pops the saved LR (which is EXC_RETURN)
     * into PC, triggering the exception return mechanism. */
}

/* Naked SVC trampoline — determines stack used, reads SVC number,
 * dispatches to either FreeRTOS (SVC#0) or our custom handler. */
__attribute__((naked)) void SVC_Handler(void)
{
    __asm volatile(
        "TST    LR, #0x04        \n"  /* Which stack was used? */
        "ITE    EQ               \n"
        "MRSEQ  R0, MSP          \n"  /* LR[2]=0 → MSP */
        "MRSNE  R0, PSP          \n"  /* LR[2]=1 → PSP */
        "LDR    R1, [R0, #24]    \n"  /* R1 = stacked PC */
        "LDRB   R1, [R1, #-2]    \n"  /* R1 = SVC number byte */
        "CBZ    R1, 1f           \n"  /* SVC#0 → FreeRTOS */
        "B      SVC_Handler_C    \n"  /* SVC#1/2 → custom (R0 = stack) */
        "1:                      \n"
        "B      vPortSVCHandler  \n"  /* Tail-branch to FreeRTOS */
    );
}

/* ═══════════════════════════════════════════════════════════════════════
 *  EXTI for B1 (PC13)
 * ═══════════════════════════════════════════════════════════════════════ */
void EXTI15_10_IRQHandler(void)
{
    HAL_GPIO_EXTI_IRQHandler(GPIO_PIN_13);  /* B1 = PC13 */
}

/* USER CODE END 1 */
