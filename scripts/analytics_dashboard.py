import pandas as pd
import os

def generate_dashboard():
    DB_FILE = "student_progress.csv"
    
    if not os.path.exists(DB_FILE):
        print("No practice history found. Run the learning tutor module first!")
        return

    df = pd.read_csv(DB_FILE)
    if df.empty:
        print("Dashboard is empty. Complete some practice attempts first.")
        return

    # Calculate Core Metrics
    total_attempts = len(df)
    total_correct = df['Is_Correct'].sum()
    overall_accuracy = (total_correct / total_attempts) * 100
    avg_confidence = df['Confidence'].mean() * 100

    print("\n" + "="*50)
    print(" 📊 STUDENT PROGRESS & ANALYTICS DASHBOARD 📊")
    print("="*50)
    print(f"Total Practice Attempts : {total_attempts}")
    print(f"Overall Accuracy        : {overall_accuracy:.1f}%")
    print(f"Average AI Confidence   : {avg_confidence:.1f}%")
    
    # Calculate Alphabet Strengths & Weaknesses
    stats = df.groupby('Target_Alphabet')['Is_Correct'].agg(['count', 'sum']).reset_index()
    stats['accuracy'] = (stats['sum'] / stats['count']) * 100
    stats = stats.sort_values(by='accuracy', ascending=False)
    
    print("\n🏆 Strongest Alphabets (Highest Accuracy):")
    strongest = stats.head(3)
    for _, row in strongest.iterrows():
        print(f"   - Letter {row['Target_Alphabet']}: {row['accuracy']:.0f}% ({row['sum']}/{row['count']} correct)")
        
    print("\n⚠️ Weakest Alphabets (Needs Practice):")
    weakest = stats.tail(3)
    for _, row in weakest.iterrows():
        print(f"   - Letter {row['Target_Alphabet']}: {row['accuracy']:.0f}% ({row['sum']}/{row['count']} correct)")

    print("\n🕒 Recent Practice History (Last 5 attempts):")
    recent = df.tail(5)[['Timestamp', 'Target_Alphabet', 'Predicted_Alphabet', 'Is_Correct']]
    # Format boolean to Pass/Fail
    recent['Is_Correct'] = recent['Is_Correct'].map({True: 'PASSED', False: 'FAILED'})
    print(recent.to_string(index=False))
    print("="*50 + "\n")

if __name__ == "__main__":
    generate_dashboard()