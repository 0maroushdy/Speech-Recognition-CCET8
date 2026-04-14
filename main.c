/*
 * main.c – Speech Recognition System for ATmega32A
 * Phase 4: Hardware setup, ADC sampling, and serial waveform verification
 *
 * This file:
 *   1. Initialises ADC, Timer1 (8 kHz), UART, and LED outputs
 *   2. Waits for an energy threshold to detect speech onset
 *   3. Records a fixed-length audio buffer
 *   4. Dumps the waveform over UART for serial plotter verification
 *
 * Phase 5 additions (not yet active):
 *   - Feature extraction on the recorded buffer
 *   - Template matching against word_templates.h
 *   - LED output activation
 */

#include "config.h"
#include "adc.h"
#include "timer.h"
#include "uart.h"

#include <avr/io.h>
#include <avr/interrupt.h>
#include <util/delay.h>
#include <string.h>

/* ── Forward declarations ──────────────────────────────────────────── */
static void     io_init(void);
static uint8_t  detect_speech(void);
static void     dump_waveform(void);
static void     set_led(uint8_t word_index);

/* ── Main ──────────────────────────────────────────────────────────── */

int main(void) {

    /* Initialise peripherals */
    io_init();
    uart_init(BAUD_RATE);
    adc_init();
    timer1_init_8khz();
    sei();                          /* Enable global interrupts          */

    uart_puts("=== Speech Recognition System ===\r\n");
    uart_puts("Phase 4 – Hardware verification\r\n");
    uart_puts("Waiting for speech...\r\n");

    while (1) {

        /* ── Stage 1: Wait for speech onset ────────────────────────── */
        if (detect_speech()) {

            uart_puts("[REC] Recording...\r\n");

            /* ── Stage 2: Record buffer via Timer1 ISR ─────────────── */
            timer1_start();
            while (!recording_done) {
                /* CPU is free here – ISR fills buffer in background   */
            }

            uart_puts("[REC] Done. Samples: ");
            uart_put_int(sample_index);
            uart_newline();

            /* ── Stage 3: Dump waveform for serial plotter ─────────── */
            dump_waveform();

            /*
             * ── Stage 4: (Phase 5) Feature extraction & matching ──
             *
             * TODO in Phase 5:
             *   float features[N_FEATURES];
             *   extract_features_mcu(sample_buffer, sample_index, features);
             *   uint8_t best = classify(features);
             *   set_led(best);
             *   uart_puts("Detected: ");
             *   uart_puts(word_names[best]);
             *   uart_newline();
             */

            /* For now, blink all LEDs to confirm recording worked */
            LED_PORT = 0xFF;
            _delay_ms(300);
            LED_PORT = 0x00;

            uart_puts("Ready.\r\n\r\n");
            _delay_ms(500);         /* debounce / cool-down              */
        }
    }

    return 0;
}

/* ── I/O initialisation ────────────────────────────────────────────── */

static void io_init(void) {
    /* LEDs on PORTB (all outputs) */
    LED_DDR  = LED_MASK;
    LED_PORT = 0x00;

    /* Optional trigger button on PD2 (input, pull-up) */
    DDRD  &= ~(1 << TRIGGER_BTN_BIT);
    PORTD |=  (1 << TRIGGER_BTN_BIT);
}

/* ── Speech onset detection ────────────────────────────────────────── */

/**
 * Read a short burst of ADC samples and compute mean energy.
 * Returns 1 if energy exceeds ENERGY_THRESHOLD (speech detected).
 *
 * Uses a small sliding window (32 samples) so it runs without
 * disturbing the main sampling timer.
 */
static uint8_t detect_speech(void) {
    #define DET_WINDOW 32
    uint16_t energy = 0;

    for (uint8_t i = 0; i < DET_WINDOW; i++) {
        int16_t s = (int16_t)adc_read() - 128;   /* centre around zero */
        energy += (uint16_t)(s * s);
    }
    energy /= DET_WINDOW;

    return (energy > ENERGY_THRESHOLD) ? 1 : 0;
}

/* ── Waveform dump for serial plotter ──────────────────────────────── */

/**
 * Send raw samples over UART so you can visualise them in the Arduino
 * Serial Plotter or any compatible tool.
 * Format: one integer per line (0–255).
 */
static void dump_waveform(void) {
    uart_puts("[WAVE] Start\r\n");
    for (uint16_t i = 0; i < sample_index; i++) {
        uart_put_int((int16_t)sample_buffer[i]);
        uart_newline();
    }
    uart_puts("[WAVE] End\r\n");
}

/* ── LED control ───────────────────────────────────────────────────── */

static void set_led(uint8_t word_index) {
    if (word_index < 8) {
        LED_PORT = (1 << word_index);
    }
}
