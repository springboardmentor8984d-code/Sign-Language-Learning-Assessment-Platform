import pandas as pd
import time
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score

def run_study():
    print("Loading datasets...")
    train_df = pd.read_csv('train.csv')
    test_df = pd.read_csv('test.csv')

    X_train = train_df.iloc[:, :-1]
    y_train = train_df.iloc[:, -1]
    X_test = test_df.iloc[:, :-1]
    y_test = test_df.iloc[:, -1]

    # The three tree counts requested in your Task Document
    tree_counts = [50, 100, 200]
    
    print("\n--- Random Forest Hyperparameter Study ---")
    
    for n_trees in tree_counts:
        print(f"\nTraining with {n_trees} Trees...")
        model = RandomForestClassifier(n_estimators=n_trees, random_state=42)
        
        start_time = time.time()
        model.fit(X_train, y_train)
        training_time = time.time() - start_time
        
        y_pred = model.predict(X_test)
        
        accuracy = accuracy_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred, average='weighted', zero_division=0)
        
        print(f"Results -> Time: {training_time:.3f}s | Accuracy: {accuracy:.4f} | F1 Score: {f1:.4f}")

if __name__ == "__main__":
    run_study()