import pandas as pd
import joblib
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from ml.features import FEATURE_COLUMNS


def train_model():
    df = pd.read_csv("ml/training_data.csv")

    X = df[FEATURE_COLUMNS]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Compute sample weights to counter class imbalance
    # (GradientBoostingClassifier doesn't have class_weight param, so we use sample_weight)
    positive_weight = (y_train == 0).sum() / (y_train == 1).sum()
    sample_weights = y_train.map({1: positive_weight, 0: 1.0})

    model = GradientBoostingClassifier(
        n_estimators=100,
        max_depth=3,
        learning_rate=0.1,
        random_state=42
    )
    model.fit(X_train, y_train, sample_weight=sample_weights)

    y_pred = model.predict(X_test)
    print("Classification Report:")
    print(classification_report(y_test, y_pred, target_names=["Not Solved", "Solved"]))

    # Feature importance - useful for your report/viva
    print("\nFeature Importance:")
    for feat, importance in zip(FEATURE_COLUMNS, model.feature_importances_):
        print(f"  {feat:30s}: {importance:.3f}")

    joblib.dump(model, "ml/recommendation_model.joblib")
    print("\n Model saved to ml/recommendation_model.joblib")

    return model


if __name__ == "__main__":
    train_model()