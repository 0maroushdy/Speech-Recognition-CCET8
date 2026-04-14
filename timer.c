/*
 * timer.c – Timer1 CTC mode for 8 kHz audio sampling
 *
 * Timer1 generates an interrupt every 125 µs (8 kHz).
 * Inside the ISR we read one ADC sample and store it in the buffer.
 *
 * OCR1A calculation:
 *   F_CPU / (prescaler * sample_rate) - 1
 *   16 000 000 / (8 * 8000) - 1 = 249
 *   → Prescaler = 8, OCR1A = 249   (exact, no jitter)
 */

#include "config.h"
#include "timer.h"
#include "adc.h"
#include <avr/io.h>
#include <avr/interrupt.h>

/* ── Shared state ──────────────────────────────────────────────────── */

/*
 * IMPORTANT: BUFFER_SIZE may exceed internal SRAM.
 * For initial testing, use RECORD_DURATION_MS = 250 in config.h
 * which gives a 2000-byte buffer.
 * For the full 1-second buffer you need external SRAM.
 */
#if BUFFER_SIZE > 2000
  #warning "BUFFER_SIZE exceeds internal SRAM. Reduce RECORD_DURATION_MS or use external SRAM."
  /* Fallback to a safe size for compilation/testing */
  #define ACTUAL_BUF_SIZE 2000
#else
  #define ACTUAL_BUF_SIZE BUFFER_SIZE
#endif

volatile uint8_t  sample_buffer[ACTUAL_BUF_SIZE];
volatile uint16_t sample_index   = 0;
volatile uint8_t  recording_done = 0;

/* ── Timer1 Setup ──────────────────────────────────────────────────── */

void timer1_init_8khz(void) {
    /* CTC mode (WGM12 = 1), prescaler = 8 (CS11 = 1) */
    TCCR1A = 0;
    TCCR1B = (1 << WGM12) | (1 << CS11);

    /* TOP value for 8 kHz */
    OCR1A = (F_CPU / (8UL * SAMPLE_RATE)) - 1;   /* = 249 */

    /* Clear counter */
    TCNT1 = 0;
}

void timer1_start(void) {
    sample_index   = 0;
    recording_done = 0;
    TIFR  |= (1 << OCF1A);        /* Clear any pending flag            */
    TIMSK |= (1 << OCIE1A);       /* Enable Compare Match A interrupt  */
}

void timer1_stop(void) {
    TIMSK &= ~(1 << OCIE1A);      /* Disable interrupt                 */
}

/* ── ISR ───────────────────────────────────────────────────────────── */

ISR(TIMER1_COMPA_vect) {
    if (sample_index < ACTUAL_BUF_SIZE) {
        sample_buffer[sample_index++] = adc_read();
    } else {
        recording_done = 1;
        timer1_stop();
    }
}
