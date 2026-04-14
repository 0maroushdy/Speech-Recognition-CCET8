/*
 * uart.c – UART driver for ATmega32A
 * Used for serial debugging and waveform plotting
 */

#include "config.h"
#include "uart.h"
#include <avr/io.h>

void uart_init(uint32_t baud) {
    uint16_t ubrr = (F_CPU / (16UL * baud)) - 1;
    UBRRH = (uint8_t)(ubrr >> 8);
    UBRRL = (uint8_t)(ubrr);
    /* Enable TX and RX */
    UCSRB = (1 << TXEN) | (1 << RXEN);
    /* Frame: 8 data bits, 1 stop bit, no parity */
    UCSRC = (1 << URSEL) | (1 << UCSZ1) | (1 << UCSZ0);
}

void uart_putc(char c) {
    while (!(UCSRA & (1 << UDRE)));
    UDR = c;
}

void uart_puts(const char *s) {
    while (*s) {
        uart_putc(*s++);
    }
}

void uart_put_int(int16_t val) {
    char buf[7];
    int8_t i = 0;
    uint16_t uval;

    if (val < 0) {
        uart_putc('-');
        uval = (uint16_t)(-val);
    } else {
        uval = (uint16_t)val;
    }

    /* Build digits in reverse */
    do {
        buf[i++] = '0' + (uval % 10);
        uval /= 10;
    } while (uval > 0);

    /* Print in correct order */
    while (i > 0) {
        uart_putc(buf[--i]);
    }
}

void uart_put_float(float val, uint8_t decimals) {
    if (val < 0) {
        uart_putc('-');
        val = -val;
    }
    int16_t integer_part = (int16_t)val;
    uart_put_int(integer_part);
    uart_putc('.');

    float frac = val - (float)integer_part;
    for (uint8_t d = 0; d < decimals; d++) {
        frac *= 10.0f;
        uint8_t digit = (uint8_t)frac;
        uart_putc('0' + digit);
        frac -= digit;
    }
}

void uart_newline(void) {
    uart_putc('\r');
    uart_putc('\n');
}
