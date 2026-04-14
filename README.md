# Phase 3 – Offline Feature Extraction

## What This Does

This script processes your recorded WAV files and produces a C header file (`word_templates.h`) containing averaged feature vectors for each word. These templates are stored in Flash memory (PROGMEM) on the ATmega32A and used for template matching in Phase 5.

## Features Extracted (14 total per word)

For each audio frame (32 ms window, 16 ms hop):
1. **Short-Time Energy (STE)** – loudness of the frame
2. **Zero-Crossing Rate (ZCR)** – indicator of fricatives vs. vowels
3. **Spectral Centroid (SC)** – brightness of the sound
4. **Simplified MFCC (4 coefficients)** – compact spectral shape

These 7 per-frame features are summarised as **mean + standard deviation** across all frames → **14 features** per word.

## Folder Structure Required

```
training_data/
├── ON/
│   ├── sample_01.wav
│   ├── sample_02.wav
│   └── ... (20-30 samples)
├── OFF/
│   ├── sample_01.wav
│   └── ...
├── START/
├── STOP/
├── LEFT/
├── RIGHT/
├── UP/
└── DOWN/
```

## Recording Guidelines (Phase 2 recap)

- Use **Audacity** or any recorder
- Settings: **Mono, 8 kHz sample rate, 16-bit** (the script handles conversion)
- Record each word in isolation, 1–2 seconds per clip
- Record **20–30 samples per word**
- Record in a quiet room
- Trim silence before/after each word (the script also does auto-trimming)

## Usage

### With real recordings:
```bash
python feature_extraction.py --data_dir training_data --output word_templates.h
```

### Demo mode (synthetic templates for testing):
```bash
python feature_extraction.py --demo --output word_templates.h
```

### Custom word list:
```bash
python feature_extraction.py --data_dir my_data --words OPEN CLOSE UP DOWN LEFT RIGHT FORWARD BACK
```

## Output

The script generates `word_templates.h`:
```c
const float word_templates[WORD_COUNT][N_FEATURES] PROGMEM = {
    /* ON */  { 1.234, 0.567, ... },
    /* OFF */ { 0.891, 0.432, ... },
    ...
};
```

Copy this file into your Phase 4 project's `include/` directory.

## Dependencies

- Python 3.8+
- NumPy (`pip install numpy`)
- No other external libraries required (uses only `wave` from stdlib)
