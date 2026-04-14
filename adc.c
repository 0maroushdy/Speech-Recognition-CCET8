/*
 * adc.c – ADC driver for ATmega32A (8-bit mode)
 *
 * Configuration:
 *   - Reference  : AVCC (5 V)
 *   - Resolution : 8-bit (left-adjusted, read ADCH only)
 *   - Channel    : ADC0 (PA0)
 *   - Prescaler  : /128 → ADC clock = 125 kHz (within 50-200 kHz range)
 */

#include "config.h"
#include "adc.h"
#include <avr/io.h>

void adc_init(void) {
    /*
     * ADMUX register:
     *   REFS1:0 = 01  → AVCC as reference
     *   ADLAR   = 1   → Left adjust result (8-bit in ADCH)
     *   MUX4:0  = 00000 → ADC0 channel (PA0)
     */
    ADMUX = (1 << REFS0) | (1 << ADLAR) | (ADC_CHANNEL & 0x07);

    /*
     * ADCSRA register:
     *   ADEN  = 1   → Enable ADC
     *   ADPS2:0 = 111 → Prescaler = 128 (16 MHz / 128 = 125 kHz)
     *
     * We do NOT enable auto-trigger here; Timer1 ISR will start
     * each conversion manually for precise 8 kHz sampling.
     */
    ADCSRA = (1 << ADEN)
           | (1 << ADPS2) | (1 << ADPS1) | (1 << ADPS0);

    /* Perform one dummy conversion (first conversion takes 25 clocks) */
    ADCSRA |= (1 << ADSC);
    while (ADCSRA & (1 << ADSC));
}

uint8_t adc_read(void) {
    /* Start conversion */
    ADCSRA |= (1 << ADSC);
    /* Wait for completion */
    while (ADCSRA & (1 << ADSC));
    /* Return 8-bit result (left-adjusted → ADCH) */
    return ADCH;
}
