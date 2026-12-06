import math
import os
import struct
import wave

SAMPLE_RATE = 44100
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "public", "audio")
os.makedirs(OUT_DIR, exist_ok=True)


def write_wav(path: str, samples: list[float]) -> None:
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def generate_check_click() -> None:
    duration = 0.09
    n = int(SAMPLE_RATE * duration)
    samples = []
    for i in range(n):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 58.0) * (1.0 - math.exp(-t * 900.0))
        # Crisp dual-harmonic marimba/glass UI click
        val = (
            0.55 * math.sin(2 * math.pi * 1180.0 * t)
            + 0.30 * math.sin(2 * math.pi * 1770.0 * t)
            + 0.15 * math.sin(2 * math.pi * 2360.0 * t)
        )
        samples.append(val * env * 0.45)
    write_wav(os.path.join(OUT_DIR, "check_click.wav"), samples)


def generate_reject_blip() -> None:
    duration = 0.18
    n = int(SAMPLE_RATE * duration)
    samples = []
    for i in range(n):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 22.0) * (1.0 - math.exp(-t * 400.0))
        freq = 320.0 - 90.0 * (t / duration)
        val = 0.7 * math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(2 * math.pi * freq * 1.5 * t)
        samples.append(val * env * 0.32)
    write_wav(os.path.join(OUT_DIR, "reject_blip.wav"), samples)


def generate_ambient_synth(duration_sec: float = 120.0) -> None:
    n = int(SAMPLE_RATE * duration_sec)
    samples = [0.0] * n
    # Calm chord progression in D minor / F major9 (clean modern technical feel)
    chords = [
        (73.42, 146.83, 220.00, 261.63, 329.63),  # Dm9
        (65.41, 130.81, 196.00, 246.94, 293.66),  # Cmaj9
        (58.27, 116.54, 174.61, 220.00, 261.63),  # Bbmaj9
        (65.41, 130.81, 196.00, 220.00, 293.66),  # C6/9
    ]
    chord_len = 8.0
    bpm = 80.0
    beat_sec = 60.0 / bpm

    for i in range(n):
        t = i / SAMPLE_RATE
        # Smooth chord crossfade
        chord_pos = (t / chord_len) % len(chords)
        idx0 = int(chord_pos)
        idx1 = (idx0 + 1) % len(chords)
        frac = chord_pos - idx0
        blend = 0.5 - 0.5 * math.cos(math.pi * min(1.0, max(0.0, (frac - 0.8) / 0.2))) if frac > 0.8 else 0.0

        c0 = chords[idx0]
        c1 = chords[idx1]

        pad = 0.0
        weights = (0.30, 0.24, 0.20, 0.14, 0.12)
        for k in range(5):
            f0 = c0[k]
            f1 = c1[k]
            s0 = math.sin(2 * math.pi * f0 * t + 0.3 * math.sin(0.25 * t + k))
            s1 = math.sin(2 * math.pi * f1 * t + 0.3 * math.sin(0.25 * t + k))
            pad += weights[k] * ((1.0 - blend) * s0 + blend * s1)

        # Soft 80 BPM synth pulse (subtle, unobtrusive under voiceover)
        beat_phase = (t % beat_sec) / beat_sec
        pulse_env = math.exp(-beat_phase * 7.5) * (1.0 - math.exp(-beat_phase * 120.0))
        pulse = 0.18 * pulse_env * math.sin(2 * math.pi * c0[1] * t)

        # Subtle airy top shimmer
        shimmer = 0.03 * (0.5 + 0.5 * math.sin(2 * math.pi * 0.18 * t)) * math.sin(2 * math.pi * c0[4] * 2.0 * t)

        # Fade in (1.2s) and fade out (2.5s)
        fade_in = min(1.0, t / 1.2)
        fade_out = min(1.0, max(0.0, (duration_sec - t) / 2.5))
        samples[i] = (pad * 0.28 + pulse + shimmer) * fade_in * fade_out

    write_wav(os.path.join(OUT_DIR, "ambient_synth_120s.wav"), samples)


if __name__ == "__main__":
    generate_check_click()
    generate_reject_blip()
    generate_ambient_synth(120.0)
    print("Generated audio files in", OUT_DIR)
