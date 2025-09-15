import sys
import os
import json
import numpy as np

from extract_pitch_note_features import extract_note_vector_from_wav
from compare_dtw_pitch_note import to_difference_vector, calculate_dtw_distance

MAXLEN = 100

# Define base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def one_hot_pad(diffvec, maxlen=MAXLEN):
    # Kept for compatibility; not used by DTW path
    arr = np.array(diffvec) + 1
    arr = np.clip(arr, 0, 2)
    if len(arr) > maxlen:
        arr = arr[:maxlen]
    arr = np.pad(arr, (0, maxlen - len(arr)), 'constant', constant_values=1)
    return arr


# Load reference song note vectors once
SONG_DIR = os.path.join(BASE_DIR, 'data', 'pitch_note_features', 'songs')
song_diff_vectors = {}
for fname in os.listdir(SONG_DIR):
    if not fname.endswith('.npy'):
        continue
    notes = np.load(os.path.join(SONG_DIR, fname))
    diffvec = to_difference_vector(notes)
    song_diff_vectors[fname.replace('.npy', '')] = diffvec


def predict(hum_wav_path: str):
    notes = extract_note_vector_from_wav(hum_wav_path)
    if notes is None or len(notes) < 2:
        return {"error": "Could not extract notes from hum."}

    hum_diff = to_difference_vector(notes)
    dists = {}
    for name, song_diff in song_diff_vectors.items():
        dist = calculate_dtw_distance(hum_diff, song_diff)
        dists[name] = float(dist)

    sorted_songs = sorted(dists.items(), key=lambda x: x[1])
    top_results = [{"song": name, "distance": dist} for name, dist in sorted_songs[:3]]
    return {"top_results": top_results}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python predict_dtw.py <hum_wav_file>")
        sys.exit(1)

    hum_wav = sys.argv[1]
    result = predict(hum_wav)
    print(json.dumps(result, indent=2))


