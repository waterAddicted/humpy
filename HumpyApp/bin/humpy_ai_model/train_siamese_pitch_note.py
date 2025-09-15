from sklearn.preprocessing import MinMaxScaler
import os
import numpy as np
import random
import tensorflow as tf
from tensorflow.keras import layers, Model, Input
from sklearn.model_selection import train_test_split
from compare_dtw_pitch_note import to_difference_vector, calculate_dtw_distance, load_note_vectors
from tensorflow.keras.callbacks import EarlyStopping

MAXLEN = 100
EMB_DIM = 64
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_ROOT = os.path.join(BASE_DIR, "data", "pitch_note_features")
HUM_DIR = os.path.join(DATA_ROOT, "hums")
SONG_DIR = os.path.join(DATA_ROOT, "songs")
AUG_NOISE = 8
AUG_STRETCH = 4
AUG_SHIFT = 2


def load_diff_vectors(directory):
    diffs = {}
    for filename in os.listdir(directory):
        if filename.endswith('.npy'):
            path = os.path.join(directory, filename)
            name = os.path.splitext(filename)[0]
            notes = np.load(path)
            if len(notes) < 2:
                continue
            diff_vec = to_difference_vector(notes)
            diffs[name] = diff_vec
    return diffs


hum_diffs = load_diff_vectors(HUM_DIR)
song_diffs = load_diff_vectors(SONG_DIR)


def augment_diffvec(diffvec):
    aug = []
    for _ in range(AUG_NOISE):
        v = diffvec.copy()
        if len(v) > 0:
            idx = np.random.choice(len(v), min(2, len(v)), replace=False)
            for i in idx:
                v[i] = np.random.choice([-1, 0, 1])
        aug.append(v)
    for _ in range(AUG_STRETCH):
        v = diffvec.copy()
        if len(v) > 2 and np.random.rand() < 0.5:
            idx = np.random.randint(0, len(v))
            v = np.delete(v, idx)
        elif len(v) > 0:
            idx = np.random.randint(0, len(v))
            v = np.insert(v, idx, v[idx])
        aug.append(v)
    # Random shift
    for _ in range(AUG_SHIFT):
        v = diffvec.copy()
        shift = np.random.randint(1, 4)
        if np.random.rand() < 0.5:
            v = np.roll(v, shift)
        else:
            v = np.roll(v, -shift)
        aug.append(v)
    return aug


def _bin_durations_from_diff(diffvec):
    if len(diffvec) == 0:
        return np.array([], dtype=np.int32)
    runs = []
    count = 1
    for i in range(1, len(diffvec)):
        if diffvec[i] == diffvec[i - 1]:
            count += 1
        else:
            runs.extend([count] * count)
            count = 1
    runs.extend([count] * count)
    runs = np.array(runs[:len(diffvec)])
    bins = np.digitize(runs, [1, 3, 5, 8], right=True)  # 0..4
    return bins.astype(np.int32)


def one_hot_pad_features(diffvec, maxlen=MAXLEN, use_rhythm=True):
    arr = np.array(diffvec) + 1  # -1,0,1 -> 0,1,2
    arr = np.clip(arr, 0, 2)
    if len(arr) > maxlen:
        arr = arr[:maxlen]
    arr = np.pad(arr, (0, maxlen - len(arr)), 'constant', constant_values=1)
    pitch_oh = tf.one_hot(arr, 3).numpy()

    if not use_rhythm:
        return pitch_oh

    dur_bins = _bin_durations_from_diff(np.array(diffvec, dtype=np.int32))
    if len(dur_bins) > maxlen:
        dur_bins = dur_bins[:maxlen]
    dur_bins = np.pad(dur_bins, (0, maxlen - len(dur_bins)),
                      'constant', constant_values=2)
    rhythm_oh = tf.one_hot(dur_bins, 5).numpy()
    return np.concatenate([pitch_oh, rhythm_oh], axis=-1)


X1, X2, y = [], [], []
for hum_name, hum_vec in hum_diffs.items():
    song_name = hum_name.replace("hum_", "").replace("_1", "")
    # Pozitiv
    if song_name in song_diffs:
        X1.append(one_hot_pad_features(hum_vec))
        X2.append(one_hot_pad_features(song_diffs[song_name]))
        y.append(1)
        for aug_vec in augment_diffvec(hum_vec):
            X1.append(one_hot_pad_features(aug_vec))
            X2.append(one_hot_pad_features(song_diffs[song_name]))
            y.append(1)
    # Hard negative mining
    dtw_scores = []
    for neg in song_diffs:
        if neg == song_name:
            continue
        score = calculate_dtw_distance(hum_vec, song_diffs[neg])
        dtw_scores.append((neg, score))
    dtw_scores.sort(key=lambda x: x[1])
    hard_negs = [neg for neg, _ in dtw_scores[:2]]
    for neg in hard_negs:
        X1.append(one_hot_pad_features(hum_vec))
        X2.append(one_hot_pad_features(song_diffs[neg]))
        y.append(0)
        for aug_vec in augment_diffvec(hum_vec):
            X1.append(one_hot_pad_features(aug_vec))
            X2.append(one_hot_pad_features(song_diffs[neg]))
            y.append(0)
X1, X2, y = np.array(X1), np.array(X2), np.array(y)


X1_train, X1_test, X2_train, X2_test, y_train, y_test = train_test_split(
    X1, X2, y, test_size=0.2, random_state=42)


def build_siamese(input_length=MAXLEN, feature_dim=8, emb_dim=EMB_DIM):
    inp = Input(shape=(input_length, feature_dim))
    x = layers.Masking()(inp)
    x = layers.Bidirectional(layers.LSTM(32, return_sequences=True))(x)
    x = layers.Dropout(0.4)(x)
    x = layers.GlobalAveragePooling1D()(x)
    x = layers.Dense(emb_dim, activation='linear')(x)
    model = Model(inp, x)
    return model


siamese = build_siamese()
input_a = Input(shape=(MAXLEN, 8))
input_b = Input(shape=(MAXLEN, 8))
emb_a = siamese(input_a)
emb_b = siamese(input_b)
distance = layers.Lambda(lambda x: tf.norm(
    x[0] - x[1], axis=1, keepdims=True))([emb_a, emb_b])
siamese_model = Model([input_a, input_b], distance)


def contrastive_loss(y_true, y_pred, margin=1.0):
    y_true = tf.cast(y_true, tf.float32)
    return y_true * tf.square(y_pred) + (1 - y_true) * tf.square(tf.maximum(margin - y_pred, 0))


siamese_model.compile(optimizer='adam', loss=contrastive_loss)

print("Antrenare model Siamese cu augmentare agresivă și hard negative mining...")
EPOCHS = int(os.getenv('EPOCHS', '15'))
BATCH_SIZE = int(os.getenv('BATCH_SIZE', '8'))
PATIENCE = int(os.getenv('PATIENCE', '3'))

siamese_model.fit(
    [X1_train, X2_train], y_train,
    batch_size=BATCH_SIZE,
    epochs=EPOCHS,
    validation_data=([X1_test, X2_test], y_test),
    callbacks=[EarlyStopping(
        monitor='val_loss', patience=PATIENCE, restore_best_weights=True)]
)

print("\nEvaluare Top-1/Top-3/Top-5 cu scor combinat ponderat Siamese+DTW:")
hum_notes = load_note_vectors(HUM_DIR)
song_notes = load_note_vectors(SONG_DIR)
hum_embs = {k: siamese.predict(one_hot_pad_features(to_difference_vector(v))[None, ...])[
    0] for k, v in hum_notes.items()}
song_embs = {k: siamese.predict(one_hot_pad_features(to_difference_vector(v))[None, ...])[
    0] for k, v in song_notes.items()}

top1, top3, top5 = 0, 0, 0
for hum_name, hum_emb in hum_embs.items():
    dists_siamese = []
    dists_dtw = []
    for song_name, song_emb in song_embs.items():
        dist_s = np.linalg.norm(hum_emb - song_emb)
        dist_dtw = calculate_dtw_distance(to_difference_vector(
            hum_notes[hum_name]), to_difference_vector(song_notes[song_name]))
        dists_siamese.append(dist_s)
        dists_dtw.append(dist_dtw)
    # Normalizez scorurile
    siamese_arr = np.array(dists_siamese).reshape(-1, 1)
    dtw_arr = np.array(dists_dtw).reshape(-1, 1)
    scaler = MinMaxScaler()
    siamese_norm = scaler.fit_transform(siamese_arr).flatten()
    dtw_norm = scaler.fit_transform(dtw_arr).flatten()
    # Scor combinat ponderat
    combined = 0.7 * siamese_norm + 0.3 * dtw_norm
    song_names = list(song_embs.keys())
    sorted_idx = np.argsort(combined)
    best = song_names[sorted_idx[0]]
    top3list = [song_names[i] for i in sorted_idx[:3]]
    top5list = [song_names[i] for i in sorted_idx[:5]]
    true_song = hum_name.replace("hum_", "").replace("_1", "")
    if best == true_song:
        top1 += 1
    if true_song in top3list:
        top3 += 1
    if true_song in top5list:
        top5 += 1
    print(f"Fredonare: {hum_name} → Predicted: {best} | Real: {true_song} | In top 3: {'✅' if true_song in top3list else '❌'} | In top 5: {'✅' if true_song in top5list else '❌'}")
print(f"\nTop 1 accuracy: {top1/len(hum_embs)*100:.2f}%")
print(f"Top 3 accuracy: {top3/len(hum_embs)*100:.2f}%")
print(f"Top 5 accuracy: {top5/len(hum_embs)*100:.2f}%")


OUT_DIR = os.path.join(BASE_DIR, "model")
os.makedirs(OUT_DIR, exist_ok=True)
siamese.save(os.path.join(OUT_DIR, "siamese_model_rhythm.h5"))
siamese_model.save(os.path.join(OUT_DIR, "siamese_full_model_rhythm.h5"))
print(f"Modelul antrenat cu ritm a fost salvat în: {OUT_DIR}")
