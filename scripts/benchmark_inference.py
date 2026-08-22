import pandas as pd
import time
import numpy as np
from sklearn.ensemble import RandomForestClassifier

def run_benchmark():
    print("Loading data and training model for benchmark...")
    train_df = pd.read_csv('train.csv')
    test_df = pd.read_csv('test.csv')

    X_train = train_df.iloc[:, :-1]
    y_train = train_df.iloc[:, -1]
    X_test = test_df.iloc[:, :-1]
    
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    print("\n--- Starting Real-Time Inference Benchmark ---")
    print("Simulating 1,000 live webcam frames...")
    
    # Grab 1000 random samples from the test set to simulate a continuous video feed
    sample_frames = X_test.sample(n=1000, replace=True, random_state=42).values
    
    inference_times = []
    
    for frame in sample_frames:
        # Reshape is needed because predict expects a 2D array, even for one sample
        single_frame_data = frame.reshape(1, -1)
        
        # time.perf_counter() is highly precise for micro-measurements
        start_time = time.perf_counter() 
        _ = model.predict(single_frame_data)
        end_time = time.perf_counter()
        
        inference_times.append(end_time - start_time)
        
    avg_time_sec = np.mean(inference_times)
    avg_time_ms = avg_time_sec * 1000
    fps = 1 / avg_time_sec if avg_time_sec > 0 else float('inf')
    
    print(f"\nBenchmark Complete!")
    print(f"Average Inference Time per Frame: {avg_time_ms:.3f} milliseconds")
    print(f"Estimated Max Framerate: {fps:.0f} FPS")
    
    if fps >= 30:
        print("Status: PASSED. The model is easily fast enough for real-time webcam video.")
    else:
        print("Status: WARNING. The model is too slow and may cause video lag.")

if __name__ == "__main__":
    run_benchmark()