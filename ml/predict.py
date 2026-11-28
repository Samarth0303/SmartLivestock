import os
import joblib
import pandas as pd
import numpy as np

def load_ml_model():
    ml_dir = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(ml_dir, 'model.pkl')
    if not os.path.exists(model_path):
        # Auto-train if model file missing
        from ml.train_model import train_and_evaluate
        train_and_evaluate()
    return joblib.load(model_path)

# Global model instance
try:
    _MODEL = load_ml_model()
except Exception:
    _MODEL = None

def predict_disease_risk(
    body_temperature: float,
    heart_rate: int,
    activity_level: str,  # 'LOW', 'NORMAL', 'HIGH'
    food_intake: float,
    water_intake: float,
    weight_change: float = 0.0,
    age: float = 3.0,
    previous_disease_count: int = 0
):
    """
    Predicts livestock disease risk level based on vitals observation.
    
    DISCLAIMER: AI output is a risk estimate for monitoring purposes 
    and is NOT a veterinary diagnosis.
    """
    global _MODEL
    if _MODEL is None:
        _MODEL = load_ml_model()

    # Map activity level enum to numerical representation
    activity_map = {'LOW': 0, 'NORMAL': 1, 'HIGH': 2}
    act_num = activity_map.get(activity_level.upper(), 1)

    features_df = pd.DataFrame([{
        'body_temperature': body_temperature,
        'heart_rate': heart_rate,
        'activity_level': act_num,
        'food_intake': food_intake,
        'water_intake': water_intake,
        'weight_change': weight_change,
        'age': age,
        'previous_disease_count': previous_disease_count
    }])

    # Predict risk level and probability distribution
    pred_risk = _MODEL.predict(features_df)[0]
    probs = _MODEL.predict_proba(features_df)[0]
    classes = list(_MODEL.classes_)

    # Calculate confidence risk score for predicted class
    risk_idx = classes.index(pred_risk)
    confidence = float(probs[risk_idx] * 100.0)

    # Derive plausible condition hint
    if pred_risk == 'HIGH':
        if body_temperature >= 40.0:
            condition = 'High Risk: Febrile Illness / Mastitis or Acute Systemic Infection'
        elif food_intake < 7.0:
            condition = 'High Risk: Severe Digestive Disorder / Anorexia'
        else:
            condition = 'High Risk: Acute Bovine Distress / Infection'
    elif pred_risk == 'MEDIUM':
        if body_temperature >= 39.2:
            condition = 'Moderate Risk: Mild Fever / Early Inflammatory Response'
        elif activity_level == 'LOW':
            condition = 'Moderate Risk: Lethargy / Physical Discomfort'
        else:
            condition = 'Moderate Risk: Elevated Vitals / Monitoring Advised'
    else:
        condition = 'Low Risk: Baseline Vitals Within Normal Physiological Range'

    return {
        'predicted_risk': pred_risk,
        'risk_score': round(confidence, 2),
        'possible_condition': condition,
        'disclaimer': 'AI output is a risk estimate for monitoring purposes and is not a veterinary diagnosis.'
    }

if __name__ == '__main__':
    # Test example predictions
    print("Testing ML Predictor:")
    print("1. High risk test:", predict_disease_risk(body_temperature=40.3, heart_rate=95, activity_level='LOW', food_intake=5.0, water_intake=20.0))
    print("2. Low risk test:", predict_disease_risk(body_temperature=38.4, heart_rate=62, activity_level='NORMAL', food_intake=14.5, water_intake=45.0))
