#!/usr/bin/env python3
"""
Phase 3 - Offline Feature Extraction for ATmega32A Speech Recognition
=====================================================================
This script:
  1. Reads WAV files organised in per-word folders.
  2. Extracts lightweight features suitable for an 8-bit MCU:
       • Short-Time Energy  (STE)
       • Zero-Crossing Rate (ZCR)
       • Spectral Centroid   (SC)
       • Simplified MFCC     (first 4 coefficients)
  3. Averages feature vectors across all samples of each word.
  4. Writes the result into a C header file (word_templates.h).

Expected folder layout
----------------------
  training_data/
      ON/
          sample_01.wav
          sample_02.wav
          ...
      OFF/
          sample_01.wav
          ...
      ... (8 word folders total)

Usage
-----
  python feature_extraction.py --data_dir training_data --output word_templates.h
"""

import os
import sys
import argparse
import numpy as np
from pathlib import Path

# ---------------------------------------------------------------------------
# Audio I/O
# ---------------------------------------------------------------------------

def load_wav(filepath: str, target_sr: int = 8000) -> np.ndarray:
    """
    Load a WAV file, convert to mono, resample to target_sr, normalise to
    8-bit unsigned range [0, 255] to mirror the ATmega32A ADC output.
    """
    import wave

    with wave.open(filepath, "rb") as wf:
        n_channels = wf.getnchannels()
        sampwidth  = wf.getsampwidth()
        framerate  = wf.getframerate()
        n_frames   = wf.getnframes()
        raw        = wf.readframes(n_frames)

    # Convert raw bytes to numpy array
    if sampwidth == 1:
        samples = np.frombuffer(raw, dtype=np.uint8).astype(np.float64) - 128.0
    elif sampwidth == 2:
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float64)
    elif sampwidth == 4:
        samples = np.frombuffer(raw, dtype=np.int32).astype(np.float64)
    else:
        raise ValueError(f"Unsupported sample width: {sampwidth}")

    # Mono mixdown
    if n_channels > 1:
        samples = samples.reshape(-1, n_channels).mean(axis=1)

    # Resample to target_sr using linear interpolation
    if framerate != target_sr:
        duration = len(samples) / framerate
        n_target = int(duration * target_sr)
        x_old = np.linspace(0, 1, len(samples))
        x_new = np.linspace(0, 1, n_target)
        samples = np.interp(x_new, x_old, samples)

    # Normalise to [0, 255] (unsigned 8-bit, same as ATmega32A ADC)
    s_min, s_max = samples.min(), samples.max()
    if s_max - s_min < 1e-9:
        samples = np.full_like(samples, 128.0)
    else:
        samples = (samples - s_min) / (s_max - s_min) * 255.0

    return samples


# ---------------------------------------------------------------------------
# Preprocessing
# ---------------------------------------------------------------------------

FRAME_SIZE    = 256          # samples per frame  (32 ms at 8 kHz)
FRAME_STEP    = 128          # hop size            (16 ms, 50% overlap)
SAMPLE_RATE   = 8000
ENERGY_THRESH = 5.0          # silence threshold on normalised energy

def trim_silence(signal: np.ndarray) -> np.ndarray:
    """Remove leading/trailing silence based on short-time energy."""
    centered = signal - 128.0  # centre around zero
    n_frames = 1 + (len(centered) - FRAME_SIZE) // FRAME_STEP
    energies = np.array([
        np.mean(centered[i * FRAME_STEP : i * FRAME_STEP + FRAME_SIZE] ** 2)
        for i in range(n_frames)
    ])
    thresh = ENERGY_THRESH
    active = np.where(energies > thresh)[0]
    if len(active) == 0:
        return centered  # nothing to trim
    start = active[0]  * FRAME_STEP
    end   = active[-1] * FRAME_STEP + FRAME_SIZE
    return centered[start:end]


def frame_signal(signal: np.ndarray) -> np.ndarray:
    """Split a centred signal into overlapping frames."""
    n_frames = 1 + (len(signal) - FRAME_SIZE) // FRAME_STEP
    frames = np.zeros((n_frames, FRAME_SIZE))
    for i in range(n_frames):
        frames[i] = signal[i * FRAME_STEP : i * FRAME_STEP + FRAME_SIZE]
    return frames


# ---------------------------------------------------------------------------
# Feature extraction helpers
# ---------------------------------------------------------------------------

def short_time_energy(frames: np.ndarray) -> np.ndarray:
    """Mean squared energy per frame."""
    return np.mean(frames ** 2, axis=1)


def zero_crossing_rate(frames: np.ndarray) -> np.ndarray:
    """Proportion of sign changes per frame."""
    signs = np.sign(frames)
    # Count transitions (ignore zeros by treating them as positive)
    signs[signs == 0] = 1
    zcr = np.sum(np.abs(np.diff(signs, axis=1)), axis=1) / (2.0 * FRAME_SIZE)
    return zcr


def spectral_centroid(frames: np.ndarray) -> np.ndarray:
    """
    Frequency-domain centroid for each frame.
    Returns normalised centroid in [0, 1] relative to Nyquist.
    """
    n_fft = FRAME_SIZE
    window = np.hamming(FRAME_SIZE)
    centroids = []
    freqs = np.linspace(0, 0.5, n_fft // 2 + 1)  # normalised freq
    for frame in frames:
        spectrum = np.abs(np.fft.rfft(frame * window))
        total = spectrum.sum()
        if total < 1e-9:
            centroids.append(0.0)
        else:
            centroids.append(np.sum(freqs * spectrum) / total)
    return np.array(centroids)


def simplified_mfcc(frames: np.ndarray, n_coeffs: int = 4) -> np.ndarray:
    """
    Simplified MFCC using a small triangular filter bank on the magnitude
    spectrum.  We use 10 Mel-spaced filters and keep the first n_coeffs
    DCT coefficients (excluding c0 energy).
    """
    n_fft   = FRAME_SIZE
    n_filts = 10
    window  = np.hamming(FRAME_SIZE)

    # Build triangular Mel filter bank
    def hz_to_mel(hz):  return 2595.0 * np.log10(1.0 + hz / 700.0)
    def mel_to_hz(mel): return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)

    low_mel  = hz_to_mel(0)
    high_mel = hz_to_mel(SAMPLE_RATE / 2)
    mel_pts  = np.linspace(low_mel, high_mel, n_filts + 2)
    hz_pts   = mel_to_hz(mel_pts)
    bin_pts  = np.floor((n_fft + 1) * hz_pts / SAMPLE_RATE).astype(int)

    fbank = np.zeros((n_filts, n_fft // 2 + 1))
    for m in range(n_filts):
        f_left  = bin_pts[m]
        f_center = bin_pts[m + 1]
        f_right = bin_pts[m + 2]
        for k in range(f_left, f_center):
            if f_center != f_left:
                fbank[m, k] = (k - f_left) / (f_center - f_left)
        for k in range(f_center, f_right):
            if f_right != f_center:
                fbank[m, k] = (f_right - k) / (f_right - f_center)

    mfccs = []
    for frame in frames:
        spectrum = np.abs(np.fft.rfft(frame * window)) ** 2
        mel_spec = fbank @ spectrum
        mel_spec = np.where(mel_spec < 1e-10, 1e-10, mel_spec)
        log_mel  = np.log(mel_spec)
        # Type-II DCT (manual, to avoid scipy dependency)
        N = len(log_mel)
        dct = np.zeros(n_coeffs)
        for k in range(n_coeffs):
            dct[k] = np.sum(log_mel * np.cos(np.pi * (k + 1) *
                            (np.arange(N) + 0.5) / N))
        mfccs.append(dct)

    return np.array(mfccs)


# ---------------------------------------------------------------------------
# Full feature vector for one utterance
# ---------------------------------------------------------------------------

# Features per frame: STE(1) + ZCR(1) + SC(1) + MFCC(4) = 7
# We summarise across frames with: mean + std  → 14 features total
N_FEATURES = 14

def extract_features(signal_8bit: np.ndarray) -> np.ndarray:
    """
    Extract a fixed-length feature vector from a single utterance.
    Returns shape (N_FEATURES,).
    """
    centered = trim_silence(signal_8bit)
    if len(centered) < FRAME_SIZE:
        # pad short signals
        centered = np.pad(centered, (0, FRAME_SIZE - len(centered)))
    frames = frame_signal(centered)

    ste  = short_time_energy(frames)
    zcr  = zero_crossing_rate(frames)
    sc   = spectral_centroid(frames)
    mfcc = simplified_mfcc(frames, n_coeffs=4)

    # Stack per-frame features: shape (n_frames, 7)
    per_frame = np.column_stack([ste, zcr, sc, mfcc])

    # Summarise: mean and standard deviation across frames
    feat_mean = per_frame.mean(axis=0)   # 7
    feat_std  = per_frame.std(axis=0)    # 7
    return np.concatenate([feat_mean, feat_std])   # 14


# ---------------------------------------------------------------------------
# Process entire dataset
# ---------------------------------------------------------------------------

def process_dataset(data_dir: str, words: list[str]) -> dict:
    """
    Process all samples for each word and return a dict:
       word -> averaged feature vector (N_FEATURES,)
    Also prints per-word stats.
    """
    templates = {}
    for word in words:
        word_dir = os.path.join(data_dir, word)
        if not os.path.isdir(word_dir):
            print(f"[WARNING] Folder not found: {word_dir} – skipping '{word}'")
            continue
        wav_files = sorted([
            f for f in os.listdir(word_dir)
            if f.lower().endswith(".wav")
        ])
        if not wav_files:
            print(f"[WARNING] No .wav files in {word_dir} – skipping '{word}'")
            continue

        features_list = []
        for wf in wav_files:
            path = os.path.join(word_dir, wf)
            try:
                sig = load_wav(path, target_sr=SAMPLE_RATE)
                feat = extract_features(sig)
                features_list.append(feat)
            except Exception as e:
                print(f"  [ERROR] {path}: {e}")

        if features_list:
            all_feats = np.array(features_list)
            avg_feat  = all_feats.mean(axis=0)
            templates[word] = avg_feat
            print(f"  {word:>8s}: {len(features_list)} samples processed  "
                  f"(feature range [{avg_feat.min():.3f}, {avg_feat.max():.3f}])")
        else:
            print(f"  {word:>8s}: NO valid samples")

    return templates


# ---------------------------------------------------------------------------
# Generate C header file
# ---------------------------------------------------------------------------

def write_header(templates: dict, output_path: str, words: list[str]):
    """
    Write word_templates.h containing:
      - WORD_COUNT, N_FEATURES defines
      - word_names[] string array
      - word_templates[][N_FEATURES] feature matrix (stored in PROGMEM)
    """
    # Keep only words that have templates, preserve order
    active_words = [w for w in words if w in templates]
    n_words = len(active_words)

    with open(output_path, "w") as f:
        f.write("/*\n")
        f.write(" * word_templates.h\n")
        f.write(" * Auto-generated by feature_extraction.py\n")
        f.write(" * DO NOT EDIT MANUALLY\n")
        f.write(" *\n")
        f.write(f" * Words : {n_words}\n")
        f.write(f" * Features per word: {N_FEATURES}\n")
        f.write(f" *   [0..6]  = mean of (STE, ZCR, SC, MFCC1-4)\n")
        f.write(f" *   [7..13] = std  of (STE, ZCR, SC, MFCC1-4)\n")
        f.write(" */\n\n")
        f.write("#ifndef WORD_TEMPLATES_H\n")
        f.write("#define WORD_TEMPLATES_H\n\n")
        f.write("#include <avr/pgmspace.h>\n\n")
        f.write(f"#define WORD_COUNT   {n_words}\n")
        f.write(f"#define N_FEATURES   {N_FEATURES}\n\n")

        # Word names (useful for UART debugging)
        f.write("// Word labels (for UART debug output)\n")
        f.write("const char* const word_names[WORD_COUNT] = {\n")
        for i, w in enumerate(active_words):
            comma = "," if i < n_words - 1 else ""
            f.write(f'    "{w}"{comma}\n')
        f.write("};\n\n")

        # Feature templates stored in Flash (PROGMEM)
        f.write("// Feature templates stored in Flash memory (PROGMEM)\n")
        f.write("const float word_templates[WORD_COUNT][N_FEATURES] PROGMEM = {\n")
        for i, w in enumerate(active_words):
            vec = templates[w]
            vals = ", ".join(f"{v:12.6f}" for v in vec)
            comma = "," if i < n_words - 1 else ""
            f.write(f"    /* {w:>8s} */  {{ {vals} }}{comma}\n")
        f.write("};\n\n")
        f.write("#endif // WORD_TEMPLATES_H\n")

    print(f"\n>>> Header written to: {output_path}")
    print(f"    {n_words} words × {N_FEATURES} features")


# ---------------------------------------------------------------------------
# Demo / self-test mode – generate synthetic data if no real data exists
# ---------------------------------------------------------------------------

def generate_demo_templates(words: list[str]) -> dict:
    """
    Generate plausible synthetic feature vectors for demonstration.
    Each word gets a distinct but realistic feature profile.
    This lets you test the full pipeline before real recordings are ready.
    """
    np.random.seed(42)
    templates = {}
    for i, word in enumerate(words):
        base = np.random.uniform(0.1, 2.0, size=N_FEATURES)
        # Give each word a distinct signature by shifting different features
        base[i % N_FEATURES] += 1.5
        base[(i + 3) % N_FEATURES] += 0.8
        templates[word] = base
        print(f"  {word:>8s}: synthetic template generated")
    return templates


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Phase 3 – Offline feature extraction for ATmega32A "
                    "speech recognition"
    )
    parser.add_argument(
        "--data_dir", type=str, default="training_data",
        help="Root folder containing per-word subfolders of WAV files"
    )
    parser.add_argument(
        "--output", type=str, default="word_templates.h",
        help="Output C header file path"
    )
    parser.add_argument(
        "--words", type=str, nargs="+",
        default=["ON", "OFF", "START", "STOP", "LEFT", "RIGHT", "UP", "DOWN"],
        help="Ordered list of words to recognise"
    )
    parser.add_argument(
        "--demo", action="store_true",
        help="Generate synthetic templates for testing (no real audio needed)"
    )
    args = parser.parse_args()

    print("=" * 60)
    print("Phase 3 – Feature Extraction")
    print("=" * 60)
    print(f"Words       : {args.words}")
    print(f"Data dir    : {args.data_dir}")
    print(f"Output      : {args.output}")
    print(f"Frame size  : {FRAME_SIZE} samples ({FRAME_SIZE/SAMPLE_RATE*1000:.0f} ms)")
    print(f"Frame step  : {FRAME_STEP} samples ({FRAME_STEP/SAMPLE_RATE*1000:.0f} ms)")
    print(f"Features    : {N_FEATURES}")
    print()

    if args.demo:
        print("[DEMO MODE] Generating synthetic templates...\n")
        templates = generate_demo_templates(args.words)
    else:
        if not os.path.isdir(args.data_dir):
            print(f"[ERROR] Data directory '{args.data_dir}' not found.")
            print("        Use --demo flag to generate synthetic templates,")
            print("        or create the folder structure:")
            print(f"          {args.data_dir}/")
            for w in args.words:
                print(f"            {w}/")
                print(f"              sample_01.wav")
                print(f"              sample_02.wav")
                print(f"              ...")
            sys.exit(1)

        templates = process_dataset(args.data_dir, args.words)

    if not templates:
        print("[ERROR] No templates generated. Check your data.")
        sys.exit(1)

    write_header(templates, args.output, args.words)
    print("\nDone! Copy the header file into your AVR project's include path.\n")


if __name__ == "__main__":
    main()
