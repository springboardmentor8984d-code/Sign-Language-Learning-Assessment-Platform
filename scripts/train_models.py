import pandas as pd
import time
import json
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier  # <-- KNN Imported
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

def load_data():
    print("Loading datasets...")
    train_df = pd.read_csv('train.csv')
    test_df = pd.read_csv('test.csv')

    X_train = train_df.iloc[:, :-1]
    y_train = train_df.iloc[:, -1]
    X_test = test_df.iloc[:, :-1]
    y_test = test_df.iloc[:, -1]
    
    return X_train, y_train, X_test, y_test

def evaluate_model(model_name, model, X_train, y_train, X_test, y_test):
    print(f"\nTraining {model_name}...")
    
    start_time = time.time()
    model.fit(X_train, y_train)
    training_time = time.time() - start_time
    
    y_pred = model.predict(X_test)
    
    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, average='weighted', zero_division=0)
    recall = recall_score(y_test, y_pred, average='weighted', zero_division=0)
    f1 = f1_score(y_test, y_pred, average='weighted', zero_division=0)
    
    print(f"{model_name} Training Complete. Time: {training_time:.2f}s | Accuracy: {accuracy:.4f}")
    
    return {
        "Algorithm": model_name,
        "Training Time": round(training_time, 4),
        "Accuracy": round(accuracy, 4),
        "Precision": round(precision, 4),
        "Recall": round(recall, 4),
        "F1 Score": round(f1, 4)
    }

def run_experiment():
    X_train, y_train, X_test, y_test = load_data()
    
    # KNN has been added to the evaluation dictionary
    models = {
        "Random Forest": RandomForestClassifier(random_state=42),
        "Decision Tree": DecisionTreeClassifier(random_state=42),
        "Support Vector Machine": SVC(random_state=42),
        "K-Nearest Neighbors": KNeighborsClassifier(n_neighbors=5) # <-- KNN Initialized
    }
    
    results = []
    
    for name, model in models.items():
        metrics = evaluate_model(name, model, X_train, y_train, X_test, y_test)
        results.append(metrics)
        
    results_df = pd.DataFrame(results)
    report_path = 'experiments/experiment_001/comparison_report.csv'
    results_df.to_csv(report_path, index=False)
    
    config = {
        "dataset_version": "1.1", # Updated version
        "feature_version": "wrist_normalized_63d",
        "models_evaluated": list(models.keys()),
        "date": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    
    with open('experiments/experiment_001/experiment_config.json', 'w') as f:
        json.dump(config, f, indent=4)
        
    print(f"\n--- Experiment 001 Complete ---")
    print(f"Results saved to: {report_path}")
    print("\nComparison Summary:")
    print(results_df.to_string(index=False))

if __name__ == "__main__":
    run_experiment()