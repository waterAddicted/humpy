import sys
import os
import json
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, Model, Input

from extract_pitch_note_features import extract_note_vector_from_wav
from compare_dtw_pitch_note import to_difference_vector, calculate_dtw_distance

MAXLEN = 100
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, '..'))
ADAPTIVE_PATHS = [
    os.path.join(BASE_DIR, 'model', 'adaptive_embeds.json'),
    os.path.join(PROJECT_ROOT, 'bin', 'humpy_ai_model',
                 'model', 'adaptive_embeds.json'),
    os.path.join(PROJECT_ROOT, 'bin', 'Debug', 'humpy_ai_model',
                 'model', 'adaptive_embeds.json'),
]
ADAPTIVE_STATS_PATHS = [
    os.path.join(BASE_DIR, 'model', 'adaptive_stats.json'),
    os.path.join(PROJECT_ROOT, 'bin', 'humpy_ai_model',
                 'model', 'adaptive_stats.json'),
    os.path.join(PROJECT_ROOT, 'bin', 'Debug', 'humpy_ai_model',
                 'model', 'adaptive_stats.json'),
]


def build_siamese(input_length=MAXLEN, feature_dim=3, emb_dim=64):
    inp = Input(shape=(input_length, feature_dim))
    x = layers.Masking()(inp)
    x = layers.Bidirectional(layers.LSTM(32, return_sequences=True))(x)
    x = layers.Dropout(0.4)(x)
    x = layers.GlobalAveragePooling1D()(x)
    x = layers.Dense(emb_dim, activation='linear')(x)
    model = Model(inp, x)
    return model


def _bin_durations_from_diff(diffvec):
    # run-lengths over diff sequence to approximate rhythm of change/stasis
    if len(diffvec) == 0:
        return np.array([], dtype=np.int32)
    runs = []
    count = 1
    for i in range(1, len(diffvec)):
        if diffvec[i] == diffvec[i-1]:
            count += 1
        else:
            runs.extend([count] * count)
            count = 1
    runs.extend([count] * count)
    # fit to length
    runs = np.array(runs[:len(diffvec)])
    # bin edges chosen coarsely: 1, 2-3, 4-5, 6-8, >=9
    bins = np.digitize(runs, [1, 3, 5, 8], right=True)  # 0..4
    return bins.astype(np.int32)


def one_hot_pad_features(diffvec, maxlen=MAXLEN, use_rhythm=True):
    # Pitch direction one-hot (3)
    arr = np.array(diffvec) + 1
    arr = np.clip(arr, 0, 2)
    if len(arr) > maxlen:
        arr = arr[:maxlen]
    arr = np.pad(arr, (0, maxlen - len(arr)), 'constant', constant_values=1)
    pitch_oh = tf.one_hot(arr, 3).numpy()  # (L,3)

    if not use_rhythm:
        return pitch_oh

    # Rhythm bins one-hot (5)
    dur_bins = _bin_durations_from_diff(np.array(diffvec, dtype=np.int32))
    if len(dur_bins) > maxlen:
        dur_bins = dur_bins[:maxlen]
    dur_bins = np.pad(dur_bins, (0, maxlen - len(dur_bins)),
                      'constant', constant_values=2)  # middle bin default
    rhythm_oh = tf.one_hot(dur_bins, 5).numpy()  # (L,5)

    return np.concatenate([pitch_oh, rhythm_oh], axis=-1)  # (L,8)


def load_encoder_weights():
    # Prefer rhythm-aware model if available
    rhythm_path = os.path.join(BASE_DIR, 'model', 'siamese_model_rhythm.h5')
    encoder_path = rhythm_path if os.path.exists(
        rhythm_path) else os.path.join(BASE_DIR, 'model', 'siamese_model.h5')

    feature_dim = 8 if encoder_path.endswith('_rhythm.h5') else 3
    model = build_siamese(feature_dim=feature_dim)
    try:
        # Keras will locate the 'model_weights' group if present in a full H5 saved model
        model.load_weights(encoder_path, skip_mismatch=True)
    except TypeError:
        # For older TF versions without skip_mismatch kw
        model.load_weights(encoder_path)
    return model


def predict(hum_wav_path: str):
    # Load songs once
    song_dir = os.path.join(BASE_DIR, 'data', 'pitch_note_features', 'songs')
    song_inputs = {}
    for fname in os.listdir(song_dir):
        if not fname.endswith('.npy'):
            continue
        notes = np.load(os.path.join(song_dir, fname))
        diffvec = to_difference_vector(notes)
        # determine feature_dim from encoder
        feature_dim = model_input_dim()
        use_rhythm = (feature_dim == 8)
        song_inputs[fname.replace('.npy', '')] = one_hot_pad_features(
            diffvec, use_rhythm=use_rhythm)

    encoder = load_encoder_weights()

    # Optional adaptive embeddings (updated via feedback)
    adaptive = {}
    for path in ADAPTIVE_PATHS:
        if os.path.exists(path):
            try:
                import json as _json
                with open(path, 'r', encoding='utf-8') as f:
                    adaptive = _json.load(f)
                break
            except Exception:
                continue

    # Load stats (count/mean/M2) if available
    stats = {}
    for path in ADAPTIVE_STATS_PATHS:
        if os.path.exists(path):
            try:
                import json as _json
                with open(path, 'r', encoding='utf-8') as f:
                    stats = _json.load(f)
                break
            except Exception:
                continue

    notes = extract_note_vector_from_wav(hum_wav_path)
    if notes is None or len(notes) < 2:
        return {"error": "Could not extract notes from hum."}
    hum_diff = to_difference_vector(notes)
    feature_dim = model_input_dim()
    use_rhythm = (feature_dim == 8)
    hum_in = one_hot_pad_features(hum_diff, use_rhythm=use_rhythm)[None, ...]

    dists = {}
    hum_emb = encoder.predict(hum_in, verbose=0)[0]
    for name, song_in in song_inputs.items():
        base_emb = encoder.predict(song_in[None, ...], verbose=0)[0]
        base_dist = np.linalg.norm(hum_emb - base_emb)

        # Aggregate all adaptive entries for this song (name, name_*)
        adapt_keys = [k for k in adaptive.keys(
        ) if k == name or k.startswith(name + '_')]
        if adapt_keys:
            ad_embs = [np.array(adaptive[k], dtype=np.float32)
                       for k in adapt_keys]
            mean_adapt = np.mean(np.stack(ad_embs, axis=0), axis=0)
            adapt_dist = np.linalg.norm(hum_emb - mean_adapt)
            final_dist = min(base_dist, adapt_dist)
            if name in stats and isinstance(stats[name], dict) and 'mean' in stats[name] and 'count' in stats[name]:
                try:
                    m = float(stats[name]['mean'])
                    c = int(stats[name]['count'])
                    final_dist = 0.8 * final_dist + 0.2 * m if c > 0 else final_dist
                except Exception:
                    pass
            dists[name] = float(final_dist)
        else:
            dists[name] = float(base_dist)

    # Include any adaptive-only songs not present in song_inputs (in case the .npy is missing)
    for name, emb in adaptive.items():
        if name in dists:
            continue
        try:
            song_emb = np.array(emb, dtype=np.float32)
            dists[name] = float(np.linalg.norm(hum_emb - song_emb))
        except Exception:
            continue

    sorted_songs = sorted(dists.items(), key=lambda x: x[1])
    model_top = sorted_songs[:3]

    # Determine best adaptive candidate across songs
    best_adaptive = None
    best_adaptive_dist = float('inf')
    for name in song_inputs.keys():
        adapt_keys = [k for k in adaptive.keys(
        ) if k == name or k.startswith(name + '_')]
        if not adapt_keys:
            continue
        ad_embs = [np.array(adaptive[k], dtype=np.float32) for k in adapt_keys]
        mean_adapt = np.mean(np.stack(ad_embs, axis=0), axis=0)
        dist = float(np.linalg.norm(hum_emb - mean_adapt))
        if dist < best_adaptive_dist:
            best_adaptive_dist = dist
            best_adaptive = name

    # Optional: validate Top-2 via hum-to-hum DTW from validation hums if available
    def _song_id_from_hum_name(name: str) -> str:
        base = name.lower()
        base = base.replace('.npy', '')
        # common dataset name patterns
        for pat in ['hum_', '_hum', '_1', '_2', '_3', '_4', '_5']:
            base = base.replace(pat, '')
        return base

    best_hum = None
    best_hum_dist = float('inf')
    try:
        hum_dir = os.path.join(BASE_DIR, 'data', 'pitch_note_features', 'hums')
        if os.path.isdir(hum_dir):
            # consider only top-N candidates for speed
            candidate_names = [n for n, _ in model_top] if model_top else [
                n for n, _ in sorted_songs[:5]]
            # compute hum-to-hum DTW against any stored hum for each candidate
            for fname in os.listdir(hum_dir):
                if not fname.endswith('.npy'):
                    continue
                hum_name = fname.replace('.npy', '')
                sid = _song_id_from_hum_name(hum_name)
                if sid not in candidate_names:
                    continue
                cand_notes = np.load(os.path.join(hum_dir, fname))
                cand_diff = to_difference_vector(cand_notes)
                dist = float(calculate_dtw_distance(
                    np.array(hum_diff, dtype=np.int8), np.array(cand_diff, dtype=np.int8)))
                if dist < best_hum_dist:
                    best_hum_dist = dist
                    best_hum = sid
    except Exception:
        pass

    # Build final list (no duplicates), prefer to include un candidat independent
    used = set()
    final = []  # list of tuples: (name, dist, source)

    def _add(item):
        if item is None:
            return
        # item can be (name, dist) or (name, dist, source)
        name = item[0]
        if name in used:
            return
        # default source
        if len(item) == 2:
            final.append((item[0], item[1], 'model'))
        else:
            final.append(item)
        used.add(name)

    # Choose independent candidate
    second = None
    cand_pairs = []  # (name, dist, source)
    if best_adaptive is not None:
        cand_pairs.append((best_adaptive, best_adaptive_dist, 'adaptive'))
    if best_hum is not None:
        cand_pairs.append((best_hum, best_hum_dist, 'hum'))
    if cand_pairs:
        second = min(cand_pairs, key=lambda x: x[1])

    # 1) Always start with model top-1
    _add(model_top[0] if len(model_top) > 0 else None)

    # 2) Prefer the independent candidate dacă e diferit
    if second is not None:
        _add(second)
    # 3) Adaugă model top-2 și top-3
    if len(model_top) > 1:
        _add((model_top[1][0], model_top[1][1], 'model'))
    if len(model_top) > 2:
        _add((model_top[2][0], model_top[2][1], 'model'))

    # 4) Completează până la 4 intrări cu următoarele scoruri globale
    if len(final) < 4:
        for item in sorted_songs:
            if len(final) >= 4:
                break
            _add(item)

    # 4 results for UI
    top_results = [{"song": n, "distance": d, "source": s}
                   for n, d, s in final[:4]]
    model_only = [{"song": n, "distance": d} for n, d in model_top]
    return {"top_results": top_results, "model_only_top": model_only}


def model_input_dim():
    # Infer by checking which model exists on disk
    rhythm_path = os.path.join(BASE_DIR, 'model', 'siamese_model_rhythm.h5')
    return 8 if os.path.exists(rhythm_path) else 3


if __name__ == '__main__':
    # Modes:
    # 1) predict_siamese.py <wav> → {top_results: [...]}
    # 2) predict_siamese.py --dump-emb <wav> → {embedding: [...]} (for feedback)
    if len(sys.argv) == 3 and sys.argv[1] == '--dump-emb':
        wav = sys.argv[2]
        encoder = load_encoder_weights()
        notes = extract_note_vector_from_wav(wav)
        if notes is None or len(notes) < 2:
            print(json.dumps({"error": "Could not extract notes from hum."}))
            sys.exit(0)
        hum_diff = to_difference_vector(notes)
        feature_dim = model_input_dim()
        use_rhythm = (feature_dim == 8)
        hum_in = one_hot_pad_features(
            hum_diff, use_rhythm=use_rhythm)[None, ...]
        emb = encoder.predict(hum_in, verbose=0)[0].astype(float).tolist()
        print(json.dumps({"embedding": emb}))
        sys.exit(0)

    if len(sys.argv) != 2:
        print('Usage: python predict_siamese.py <hum_wav_file>')
        sys.exit(1)
    result = predict(sys.argv[1])
    print(json.dumps(result, indent=2))
