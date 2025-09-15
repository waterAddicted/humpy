import os
import numpy as np
import librosa

PITCH_NOTE_SONGS_DIR = "data/pitch_note_features/songs"
PITCH_NOTE_HUMS_DIR = "data/pitch_note_features/hums"


def load_note_vectors(directory):
    notes = {}
    for filename in os.listdir(directory):
        if filename.endswith('.npy'):
            path = os.path.join(directory, filename)
            name = os.path.splitext(filename)[0]
            notes[name] = np.load(path)
    return notes


def to_difference_vector(notes):
    if len(notes) < 2:
        return np.array([], dtype=np.int8)
    # Transpunere la zero (aliniază la primul element)
    notes = notes - notes[0]
    diff = np.diff(notes)
    # Up/Down/Same
    diff_vec = np.zeros_like(diff, dtype=np.int8)
    diff_vec[diff > 0] = 1
    diff_vec[diff < 0] = -1
    # Same rămâne 0
    return diff_vec


def calculate_dtw_distance(diff_seq1, diff_seq2, metric='euclidean'):
    if len(diff_seq1) < 1 or len(diff_seq2) < 1:
        return np.inf
    X = diff_seq1.reshape(1, -1)
    Y = diff_seq2.reshape(1, -1)
    D, wp = librosa.sequence.dtw(X=X, Y=Y, metric=metric, subseq=True)
    dtw_distance = D[-1, :].min()
    dtw_distance = dtw_distance / wp.shape[0]
    return dtw_distance


def match_hum_note_vector(hum_file):
    hum_notes = np.load(hum_file)
    hum_diff = to_difference_vector(hum_notes)
    all_song_notes = load_note_vectors(PITCH_NOTE_SONGS_DIR)
    results = []
    for song_id, song_notes in all_song_notes.items():
        song_diff = to_difference_vector(song_notes)
        if len(hum_diff) < 1 or len(song_diff) < 1:
            continue
        dtw_distance = calculate_dtw_distance(hum_diff, song_diff)
        results.append((song_id, dtw_distance))
    results.sort(key=lambda x: x[1])
    return results


if __name__ == "__main__":
    print("Loading song note vectors...")
    all_song_notes = load_note_vectors(PITCH_NOTE_SONGS_DIR)
    print(f"Loaded note vectors for {len(all_song_notes)} songs.")

    hum_files = [f for f in os.listdir(
        PITCH_NOTE_HUMS_DIR) if f.endswith('.npy')]
    for file in hum_files:
        print(f"\n🎤 Fredonare: {file}")
        hum_path = os.path.join(PITCH_NOTE_HUMS_DIR, file)
        results = match_hum_note_vector(hum_path)
        if results:
            best_song_id, best_score = results[0]
            print(
                f"Best Match: {best_song_id} with DTW score: {best_score:.2f}")
        else:
            print("No matches found.")
    print("\nNote difference vector matching complete.")
