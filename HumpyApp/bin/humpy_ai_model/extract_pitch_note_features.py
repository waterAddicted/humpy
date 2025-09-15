import os
import numpy as np
import librosa

SONGS_DIR = "./audio/songs"
HUMS_DIR = "./audio/hums"
PITCH_NOTE_SONGS_DIR = "data/pitch_note_features/songs"
PITCH_NOTE_HUMS_DIR = "data/pitch_note_features/hums"
os.makedirs(PITCH_NOTE_SONGS_DIR, exist_ok=True)
os.makedirs(PITCH_NOTE_HUMS_DIR, exist_ok=True)


def extract_pitch_note(filepath, sr=22050, frame_length=2048, hop_length=256, energy_thresh=0.3):
    y, sr = librosa.load(filepath, sr=sr, mono=True)
    # Pitch extraction (f0)
    f0 = librosa.yin(y, fmin=librosa.note_to_hz('C2'), fmax=librosa.note_to_hz(
        'C7'), sr=sr, frame_length=frame_length, hop_length=hop_length)
    # Energy per frame
    energy = librosa.feature.rms(
        y=y, frame_length=frame_length, hop_length=hop_length)[0]
    max_energy = np.max(energy)
    # Energy thresholding
    mask = energy > (energy_thresh * max_energy)
    f0 = f0[mask]
    # Remove unvoiced (librosa.yin returns np.nan for unvoiced)
    f0 = f0[~np.isnan(f0)]
    if len(f0) == 0:
        return None
    # Convert pitch to note (semitones relative to A4)
    notes = 12 * np.log2(f0 / 440.0)
    notes = np.round(notes)  # quantize to nearest semitone
    return notes.astype(np.int16)


def extract_note_vector_from_wav(filepath, sr=22050, frame_length=2048, hop_length=256, energy_thresh=0.3):
    """Compat layer expected by predict scripts; delegates to extract_pitch_note."""
    return extract_pitch_note(
        filepath,
        sr=sr,
        frame_length=frame_length,
        hop_length=hop_length,
        energy_thresh=energy_thresh,
    )


def process_dir(input_dir, output_dir):
    for filename in os.listdir(input_dir):
        if filename.endswith('.wav'):
            filepath = os.path.join(input_dir, filename)
            print(f"Processing {filepath}")
            notes = extract_pitch_note(filepath)
            if notes is not None and len(notes) > 0:
                out_path = os.path.join(
                    output_dir, os.path.splitext(filename)[0] + '.npy')
                np.save(out_path, notes)
                print(f"Saved note vector to {out_path}")
            else:
                print(f"[WARNING] No valid notes extracted for {filename}")


if __name__ == "__main__":
    print("Extracting pitch & note vectors for songs...")
    process_dir(SONGS_DIR, PITCH_NOTE_SONGS_DIR)
    print("Extracting pitch & note vectors for hums...")
    process_dir(HUMS_DIR, PITCH_NOTE_HUMS_DIR)
    print("Done!")
