/*
 * config.h – Project-wide configuration for Speech Recognition System
 * ATmega32A @ 16 MHz, 8 kHz audio sampling
 */

#ifndef CONFIG_H
#define CONFIG_H

/* ── Clock ─────────────────────────────────────────────────────────── */
#ifndef F_CPU
#define F_CPU           16000000UL      /* 16 MHz external crystal       */
#endif

/* ── ADC ───────────────────────────────────────────────────────────── */
#define ADC_CHANNEL     0               /* PA0 – microphone input        */
#define ADC_VREF_AVCC   1               /* Use AVCC (5 V) as reference   */
#define SAMPLE_RATE     8000            /* Audio sampling rate (Hz)      */

/* ── Audio Buffer ──────────────────────────────────────────────────── */
#define RECORD_DURATION_MS  1000        /* 1-second recording window     */
#define BUFFER_SIZE     (SAMPLE_RATE * RECORD_DURATION_MS / 1000)  /* 8000 */

/*
 * NOTE: 8000 bytes exceeds the ATmega32A internal 2 KB SRAM.
 *       You MUST use external SRAM (see Phase 4 plan) or reduce
 *       RECORD_DURATION_MS.  A 256-ms window (2048 samples) fits in
 *       internal RAM and still captures most short words.
 *
 *       For initial testing set:
 *         #define RECORD_DURATION_MS  250
 *       which gives BUFFER_SIZE = 2000 (fits in 2 KB with room to spare).
 */

/* Uncomment the line below to use a shorter buffer that fits in SRAM */
// #undef  RECORD_DURATION_MS
// #define RECORD_DURATION_MS  250

/* ── Feature Extraction ────────────────────────────────────────────── */
#define FRAME_SIZE      256             /* samples per frame (32 ms)     */
#define FRAME_STEP      128             /* hop (16 ms, 50 % overlap)     */
#define N_FEATURES      14              /* must match word_templates.h   */

/* ── Detection Thresholds ──────────────────────────────────────────── */
#define ENERGY_THRESHOLD    15          /* silence gate (ADC units²)     */
#define MATCH_THRESHOLD     50.0f       /* reject if best dist > this    */

/* ── LED Outputs ───────────────────────────────────────────────────── */
#define LED_PORT        PORTB
#define LED_DDR         DDRB
#define LED_MASK        0xFF            /* PB0-PB7, one LED per word     */

/* ── UART ──────────────────────────────────────────────────────────── */
#define BAUD_RATE       9600

/* ── Misc ──────────────────────────────────────────────────────────── */
#define TRIGGER_BTN_PIN PIND
#define TRIGGER_BTN_BIT PD2             /* optional push-button on INT0  */

#endif /* CONFIG_H */
