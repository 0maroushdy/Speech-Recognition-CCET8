# Bill of Materials – ATmega32A Speech Recognition System

| # | Reference | Component | Value | Qty | Notes |
|---|-----------|-----------|-------|-----|-------|
| 1 | U1 | ATmega32A-PU | DIP-40 | 1 | Main MCU |
| 2 | U2 | LM358N | DIP-8 | 1 | Dual op-amp (only 1 channel used) |
| 3 | MK1 | Electret Microphone | — | 1 | 2-pin, with built-in FET |
| 4 | Y1 | Crystal Oscillator | 16 MHz | 1 | HC-49S package |
| 5 | R_bias | Resistor | 2.2 kΩ | 1 | Mic bias |
| 6 | R1 | Resistor | 10 kΩ | 1 | DC bias divider (bottom) |
| 7 | R2 | Resistor | 10 kΩ | 1 | DC bias divider (top) |
| 8 | R3 | Resistor | 1 kΩ | 1 | Gain-setting |
| 9 | Rf | Resistor | 46 kΩ | 1 | Feedback (use 47 kΩ standard) |
| 10 | R_lpf | Resistor | 4.7 kΩ | 1 | Anti-aliasing filter |
| 11 | R_reset | Resistor | 10 kΩ | 1 | RESET pull-up |
| 12 | R_led1–8 | Resistor | 330 Ω | 8 | LED current limiting |
| 13 | C1 | Electrolytic Cap | 10 µF | 1 | AC coupling |
| 14 | C_lpf | Ceramic Cap | 10 nF | 1 | Anti-aliasing filter |
| 15 | C_xtal1,2 | Ceramic Cap | 22 pF | 2 | Crystal load caps |
| 16 | C_dec1,2,3 | Ceramic Cap | 100 nF | 3 | Decoupling (MCU VCC, AVCC, LM358) |
| 17 | D1–D8 | LED | 5mm, any color | 8 | Word indicators |
| 18 | J_UART | Pin Header | 1×4 | 1 | UART connection |
| 19 | J_ISP | Pin Header | 2×3 | 1 | ISP programming |
| 20 | SW1 | Tactile Switch | — | 1 | Optional recording trigger |
| 21 | — | USB-to-Serial | FTDI/CP2102/CH340 | 1 | For UART debugging |
| 22 | — | USBasp | — | 1 | For ISP programming |
| 23 | — | Breadboard | Full-size | 1 | Or PCB |
| 24 | — | Jumper Wires | — | ~30 | Assorted M-M |
| 25 | — | 5V Power Supply | Regulated | 1 | USB or bench supply |
