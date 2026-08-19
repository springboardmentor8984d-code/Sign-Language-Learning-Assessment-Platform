def extract_landmarks(results):

    all_landmarks = []

    if results.multi_hand_landmarks:

        for hand in results.multi_hand_landmarks:

            hand_landmarks = []

            for idx, landmark in enumerate(hand.landmark):

                hand_landmarks.append({

                    "id": idx,

                    "x": landmark.x,

                    "y": landmark.y,

                    "z": landmark.z

                })

            all_landmarks.append(hand_landmarks)

    return all_landmarks