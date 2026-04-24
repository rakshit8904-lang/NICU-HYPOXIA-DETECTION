"""
Random Forest model for neonatal hypoxia prediction.
Features: spo2, heart_rate, temperature, pf_index
Output:  0 = Normal, 1 = Warning, 2 = Critical
"""
import os
import pickle
import numpy as np

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'hypoxia_rf_model.pkl')


def train_and_save_model():
    """Train a Random Forest on synthetic neonatal data and save it."""
    try:
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.preprocessing import StandardScaler
        from sklearn.pipeline import Pipeline
    except ImportError:
        print("scikit-learn not installed. Using rule-based fallback.")
        return None

    np.random.seed(42)
    n = 3000

    # Feature ranges for each class
    # Normal (0): spo2 95-100, hr 120-160, temp 36.5-37.5, pf 300-500
    # Warning (1): spo2 90-95, hr 160-180 or 100-120, temp 37.5-38.5 or 36-36.5, pf 200-300
    # Critical (2): spo2 <90, hr >180 or <100, temp >38.5 or <36, pf <200

    def gen_samples(n_each):
        X, y = [], []
        for _ in range(n_each):
            # Normal
            X.append([
                np.random.uniform(95, 100),
                np.random.uniform(120, 160),
                np.random.uniform(36.5, 37.5),
                np.random.uniform(300, 500),
            ])
            y.append(0)
            # Warning
            X.append([
                np.random.uniform(90, 95),
                np.random.choice([1]) * np.random.uniform(160, 180) + (1 - np.random.choice([1])) * np.random.uniform(100, 120),
                np.random.uniform(37.5, 38.5),
                np.random.uniform(200, 300),
            ])
            y.append(1)
            # Critical
            X.append([
                np.random.uniform(75, 90),
                np.random.choice([np.random.uniform(60, 100), np.random.uniform(180, 220)]),
                np.random.choice([np.random.uniform(34, 36), np.random.uniform(38.5, 40)]),
                np.random.uniform(50, 200),
            ])
            y.append(2)
        return np.array(X), np.array(y)

    X, y = gen_samples(n)

    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('clf', RandomForestClassifier(n_estimators=100, random_state=42, max_depth=8)),
    ])
    pipeline.fit(X, y)

    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(pipeline, f)

    print("Random Forest model trained and saved.")
    return pipeline


def load_model():
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, 'rb') as f:
            return pickle.load(f)
    return None


def rule_based_predict(spo2, heart_rate, temperature, pf_index):
    """Fallback rule-based prediction when sklearn unavailable."""
    score = 0
    if spo2 < 90:
        score += 2
    elif spo2 < 95:
        score += 1

    if heart_rate > 180 or heart_rate < 100:
        score += 2
    elif heart_rate > 160 or heart_rate < 120:
        score += 1

    if temperature > 38.5 or temperature < 36.0:
        score += 2
    elif temperature > 37.5 or temperature < 36.5:
        score += 1

    if pf_index < 200:
        score += 2
    elif pf_index < 300:
        score += 1

    if score >= 4:
        return 2
    elif score >= 2:
        return 1
    return 0


_model = None


def get_model():
    global _model
    if _model is None:
        _model = load_model()
        if _model is None:
            _model = train_and_save_model()
    return _model


def predict_hypoxia(spo2, heart_rate, temperature, pf_index):
    """
    Predict hypoxia risk level.
    Returns: (level, confidence_dict)
      level: 0=Normal, 1=Warning, 2=Critical
    """
    model = get_model()
    features = np.array([[spo2, heart_rate, temperature, pf_index]])

    if model is None:
        level = rule_based_predict(spo2, heart_rate, temperature, pf_index)
        proba = {0: 0.0, 1: 0.0, 2: 0.0}
        proba[level] = 1.0
        return level, proba

    try:
        level = int(model.predict(features)[0])
        proba_arr = model.predict_proba(features)[0]
        classes = model.classes_
        proba = {int(c): float(p) for c, p in zip(classes, proba_arr)}
        return level, proba
    except Exception:
        level = rule_based_predict(spo2, heart_rate, temperature, pf_index)
        return level, {0: 0.0, 1: 0.0, 2: 0.0, level: 1.0}
