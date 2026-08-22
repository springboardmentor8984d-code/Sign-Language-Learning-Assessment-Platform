import json
import pandas as pd
import os

RECORD_FILE = "assessment_history.json"

def generate_practice_review():
    if not os.path.exists(RECORD_FILE):
        print("No practice history found! Complete a session first.")
        return

    with open(RECORD_FILE, 'r') as f:
        records = json.load(f)
        
    df = pd.DataFrame(records)
    if df.empty:
        print("Practice history is empty.")
        return

    print("\n" + "="*60)
    print(" 🎓 POST-SESSION PRACTICE REVIEW 🎓")
    print("="*60)

    # 1. Overall Score & Correct/Incorrect Count
    total = len(df)
    correct = df['is_correct'].sum()
    incorrect = total - correct
    score = (correct / total) * 100
    print(f"\n✅ OVERALL SCORE: {score:.1f}% ({correct} Correct | {incorrect} Incorrect)")

    # 2. Confidence Trend Across Attempts
    if total > 3:
        first_three = df['confidence_score'].head(3).mean() * 100
        last_three = df['confidence_score'].tail(3).mean() * 100
        trend = "Improving 📈" if last_three >= first_three else "Decreasing 📉"
        print(f"📊 CONFIDENCE TREND: {trend} (Started at {first_three:.1f}%, Ended at {last_three:.1f}%)")
    else:
        print(f"📊 AVERAGE CONFIDENCE: {(df['confidence_score'].mean() * 100):.1f}%")

    # 3. Most Common Mistakes
    mistakes_df = df[df['is_correct'] == False]
    if not mistakes_df.empty:
        print("\n⚠️ MOST COMMON MISTAKES:")
        mistakes_grouped = mistakes_df.groupby(['expected_gesture', 'predicted_gesture']).size().reset_index(name='count')
        mistakes_grouped = mistakes_grouped.sort_values('count', ascending=False).head(3)
        for _, row in mistakes_grouped.iterrows():
            print(f"   - Expected '{row['expected_gesture']}', but AI saw '{row['predicted_gesture']}' ({row['count']} times)")

        # 4. Gesture-Specific Feedback (Triggering Task 1 Logic conceptually)
        print("\n💡 CORRECTION ADVICE:")
        for expected in mistakes_grouped['expected_gesture'].unique():
            if expected == 'A':
                print(f"   - For '{expected}': Make sure all four fingers are tightly curled, thumb resting on the side.")
            elif expected == 'B':
                print(f"   - For '{expected}': Keep all fingers straight up, thumb tucked into palm.")
            elif expected == 'V':
                print(f"   - For '{expected}': Only extend index and middle fingers. Curl ring and pinky down.")
            else:
                print(f"   - For '{expected}': Review the standard reference image and ensure your hand is clearly facing the camera.")

    # 5. Recommendation Engine (Next Gestures to Practice)
    print("\n🎯 RECOMMENDED STUDY PLAN:")
    accuracy_by_letter = df.groupby('expected_gesture')['is_correct'].mean() * 100
    weakest_letters = accuracy_by_letter.sort_values().head(3)
    
    if (weakest_letters == 100).all():
        print("   - Incredible! You scored 100% on everything. Keep practicing random letters!")
    else:
        print("   Based on your lowest accuracy scores, your next session should focus on:")
        for letter, acc in weakest_letters.items():
            if acc < 100:
                print(f"   ➡️ Letter {letter} ({acc:.0f}% accuracy)")

    print("="*60 + "\n")

if __name__ == "__main__":
    generate_practice_review()