# Phase 4 – Hardware Setup Plan

## Overview

Phase 4 transforms the offline feature extraction pipeline (Phase 3) into a working embedded system. By the end of this phase you will have:

- A microphone amplifier circuit producing a clean 0–5 V audio signal
- The ATmega32A sampling that signal at 8 kHz via Timer1 + ADC
- Serial output for waveform verification on a PC plotter
- 8 LEDs ready for word-output indication

---

## 1. Circuit Blocks

### 1A – Electret Microphone Bias

| Component | Value | Purpose |
|-----------|-------|---------|
| MK1 | Electret mic | Sound transducer |
| R_bias | 2.2 kΩ | Provides DC bias current to mic |
| C1 | 10 µF electrolytic | AC-couples mic signal, blocks DC |

**Wiring:** VCC → R_bias → mic(+) / C1 input. Mic(−) → GND.

### 1B – LM358 Non-Inverting Amplifier

| Component | Value | Purpose |
|-----------|-------|---------|
| U1 | LM358 (half) | Op-amp, non-inverting config |
| R1 | 10 kΩ | DC bias divider (bottom, to GND) |
| R2 | 10 kΩ | DC bias divider (top, to VCC) |
| R3 | 1 kΩ | Gain-setting (inverting input to GND) |
| Rf | 46 kΩ | Feedback resistor |

**Gain:** 1 + Rf/R3 = 1 + 46 k/1 k = **47**

**DC operating point:** R1/R2 divider biases the non-inverting input at VCC/2 = 2.5 V, centering the output swing within the ADC's 0–5 V range.

**Tip:** If clipping occurs, reduce Rf to 22 kΩ (gain ≈ 23). If signal is too weak, increase Rf up to 100 kΩ.

### 1C – Anti-Aliasing Low-Pass Filter

| Component | Value | Purpose |
|-----------|-------|---------|
| R_lpf | 4.7 kΩ | Filter resistor |
| C_lpf | 10 nF | Filter capacitor |

**Cutoff:** fc = 1 / (2π × 4.7 kΩ × 10 nF) ≈ **3.4 kHz**

This ensures frequencies above the Nyquist limit (4 kHz at 8 kHz sampling) are attenuated.

### 1D – ATmega32A Connections

| MCU Pin | Function | Connects To |
|---------|----------|-------------|
| PA0 (ADC0) | Analog input | LPF output (ADC0_IN) |
| PB0–PB7 | Digital outputs | LED1–LED8 via 330 Ω resistors |
| PD0 (RXD) | UART receive | USB-Serial TX |
| PD1 (TXD) | UART transmit | USB-Serial RX |
| PD2 (INT0) | External interrupt | Push button (optional) |
| XTAL1, XTAL2 | Oscillator | 16 MHz crystal + 2 × 22 pF caps |
| VCC, AVCC | Power | 5 V with 100 nF decoupling caps |
| GND, AGND | Ground | Common ground plane |
| RESET | Reset | 10 kΩ pull-up to VCC |
| AREF | ADC reference | 100 nF cap to GND (using AVCC ref) |

### 1E – LED Array

8 identical circuits: **PBx → 330 Ω → LED anode → LED cathode → GND**

### 1F – Crystal Oscillator

16 MHz crystal between XTAL1 and XTAL2, with 22 pF load capacitors from each pin to GND.

### 1G – UART Header (4-pin)

| Pin | Signal | MCU Pin |
|-----|--------|---------|
| 1 | VCC | — |
| 2 | GND | — |
| 3 | TXD | PD1 |
| 4 | RXD | PD0 |

Connect to USB-to-Serial adapter (e.g., FTDI FT232, CP2102, or CH340).

### 1H – ISP Header (6-pin)

| Pin | Signal | MCU Pin |
|-----|--------|---------|
| 1 | MISO | PB6 |
| 2 | VCC | VCC |
| 3 | SCK | PB7 |
| 4 | MOSI | PB5 |
| 5 | RESET | RESET |
| 6 | GND | GND |

---

## 2. Build Steps

### Step 1: Power Supply
- Connect 5 V regulated supply to breadboard power rails
- Place 100 nF decoupling capacitors at VCC/GND and AVCC/AGND pins of ATmega32A
- Place 100 nF decoupling cap at LM358 VCC/GND

### Step 2: Crystal + Reset
- Wire 16 MHz crystal between XTAL1 (pin 13) and XTAL2 (pin 12)
- Connect 22 pF caps from each crystal pin to GND
- Connect 10 kΩ pull-up from RESET (pin 9) to VCC

### Step 3: UART
- Wire PD1 (TXD, pin 15) to USB-Serial RX
- Wire PD0 (RXD, pin 14) to USB-Serial TX
- Share GND between MCU and USB-Serial adapter

### Step 4: Microphone Amplifier
- Build the bias → coupling → amplifier → filter chain on the breadboard
- Keep analog section away from digital section to reduce noise
- Route the filter output to PA0 (pin 40)

### Step 5: LEDs
- Wire 8 LEDs with 330 Ω resistors to PB0–PB7 (pins 1–8)
- All LED cathodes to GND

### Step 6: ISP Header
- Wire the 6-pin ISP header for programming

---

## 3. Fuse Configuration

For 16 MHz external crystal oscillator:

| Fuse | Value | Meaning |
|------|-------|---------|
| Low  | 0xFF  | External crystal, max start-up time, no clock divide |
| High | 0xD9  | JTAG disabled, EESAVE off, boot size 256 words |

Program fuses with: `make fuses`

---

## 4. Verification Checklist

After building, verify each subsystem:

- [ ] **Power:** Measure 5.0 V at VCC and AVCC pins
- [ ] **Crystal:** Verify 16 MHz on oscilloscope at XTAL2
- [ ] **UART:** Flash the firmware, open serial monitor at 9600 baud. You should see the startup message
- [ ] **ADC idle:** With no sound, serial plotter should show a flat line near 128 (mid-range)
- [ ] **ADC active:** Clap or speak near the mic; serial plotter should show the waveform deflection
- [ ] **LEDs:** The firmware blinks all LEDs after a successful recording
- [ ] **Waveform quality:** Signal should be centered around 128, peaks reaching 50–200 range for normal speech

---

## 5. Files Included

```
phase4/
├── include/
│   ├── config.h            # Project-wide defines
│   ├── adc.h               # ADC driver header
│   ├── timer.h             # Timer1 driver header
│   ├── uart.h              # UART driver header
│   └── word_templates.h    # Feature templates (from Phase 3)
├── src/
│   ├── main.c              # Main application
│   ├── adc.c               # ADC implementation
│   ├── timer.c             # Timer1 + sampling ISR
│   └── uart.c              # UART implementation
├── kicad/
│   ├── speech_recog.kicad_pro   # KiCad project file
│   ├── speech_recog.kicad_sch   # KiCad schematic
│   └── analog_frontend.svg      # Circuit diagram (visual)
└── Makefile                # Build system
```

---

## 6. Build & Flash

```bash
# Compile
make all

# Check memory usage
make size

# Set fuses (only once, for new chips)
make fuses

# Flash firmware
make flash
```

---

## 7. Serial Waveform Verification

1. Open Arduino IDE Serial Plotter (or PuTTY / minicom) at **9600 baud**
2. Speak a word near the microphone
3. The firmware will detect speech onset, record 250 ms (or 1 s with external SRAM), and dump the waveform as one sample per line
4. The serial plotter will show the audio waveform
5. Verify the signal is clean, centered, and responds to speech

---

## 8. Common Issues & Fixes

| Problem | Likely Cause | Fix |
|---------|-------------|-----|
| ADC reads constant 0 or 255 | Signal out of range | Adjust Rf (amplifier gain) |
| ADC reads constant ~128, no response | Mic not connected / C1 polarity reversed | Check mic wiring and cap polarity |
| Very noisy signal | Digital noise coupling | Separate analog/digital ground, add ferrite bead on AVCC |
| No serial output | UART wiring swapped | Swap TX/RX lines |
| Chip doesn't respond | Wrong fuses / no crystal | Verify fuses, check crystal connections |
| LEDs don't light | Wrong port direction | Verify DDRB = 0xFF in code |
