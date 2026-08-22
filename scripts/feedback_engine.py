class FeedbackEngine:
    def __init__(self):
        """
        Initializes the Feedback Engine with an extensible rule dictionary.
        New rules can be added here without modifying the core logic.
        """
        self.rules = {
            'A': self._rule_A,
            'B': self._rule_B,
            'V': self._rule_V
            # Add more letters here easily!
        }

    def _get_finger_states(self, landmarks):
        """
        Helper function to detect basic landmark deviations (extended vs bent).
        MediaPipe Y-coordinates go DOWN, so tip.y < pip.y means the finger is UP.
        """
        states = {}
        # Index (tip: 8, pip: 6), Middle (12, 10), Ring (16, 14), Pinky (20, 18)
        states['index_up'] = landmarks[8].y < landmarks[6].y
        states['middle_up'] = landmarks[12].y < landmarks[10].y
        states['ring_up'] = landmarks[16].y < landmarks[14].y
        states['pinky_up'] = landmarks[20].y < landmarks[18].y
        
        # Thumb is generally evaluated on the X-axis for extension
        states['thumb_out'] = abs(landmarks[4].x - landmarks[5].x) > 0.05
        return states

    # --- EXTENSIBLE RULE DEFINITIONS ---

    def _rule_A(self, states):
        feedback = []
        if states['index_up'] or states['middle_up'] or states['ring_up'] or states['pinky_up']:
            feedback.append("Make sure all four fingers are tightly curled into a fist.")
        if not states['thumb_out']:
            feedback.append("Extend your thumb out resting against the side of your index finger.")
        return feedback

    def _rule_B(self, states):
        feedback = []
        if not (states['index_up'] and states['middle_up'] and states['ring_up'] and states['pinky_up']):
            feedback.append("Extend all four fingers straight up.")
        if states['thumb_out']:
            feedback.append("Tuck your thumb across your palm.")
        return feedback

    def _rule_V(self, states):
        feedback = []
        if not (states['index_up'] and states['middle_up']):
            feedback.append("Extend your index and middle fingers to form a 'V' shape.")
        if states['ring_up'] or states['pinky_up']:
            feedback.append("Curl your ring and pinky fingers down into your palm.")
        return feedback

    # --- CORE EVALUATOR ---

    def generate_feedback(self, expected, predicted, landmarks):
        """
        The main pipeline function. Compares expected vs predicted and 
        generates human-readable correction messages based on physical landmarks.
        """
        if expected == predicted:
            return "Perfect! Your hand shape matches exactly."

        feedback_msgs = []
        
        # 1. Structural Feedback (Landmark Deviations)
        if expected in self.rules and landmarks:
            states = self._get_finger_states(landmarks)
            structural_feedback = self.rules[expected](states)
            if structural_feedback:
                feedback_msgs.extend(structural_feedback)
                
        # 2. General Fallback Feedback
        if not feedback_msgs:
            feedback_msgs.append(f"You signed '{predicted}'. Carefully review the standard hand shape for '{expected}'.")
            
        return " ".join(feedback_msgs)

# --- Quick Test ---
if __name__ == "__main__":
    print("Feedback Engine initialized successfully. Ready to link with pipeline.")