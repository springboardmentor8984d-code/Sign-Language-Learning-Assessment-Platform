import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier

def export_model():
    print("Loading data...")
    train_df = pd.read_csv('train.csv')
    X_train = train_df.iloc[:, :-1]
    y_train = train_df.iloc[:, -1]

    print("Training final production model...")
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    # Save the trained model to a file
    model_path = 'random_forest_v1.pkl'
    joblib.dump(model, model_path)
    
    print(f"Success! Model exported to: {model_path}")

if __name__ == "__main__":
    export_model()