import json
import os
from datetime import datetime


def save_landmarks(landmarks):

    project_root = os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
            "..",
            ".."
        )
    )

    captures_folder = os.path.join(project_root, "captures")

    os.makedirs(captures_folder, exist_ok=True)

    existing_files = [
        file for file in os.listdir(captures_folder)
        if file.endswith(".json")
    ]

    file_number = len(existing_files) + 1

    filename = f"capture_{file_number:03d}.json"

    filepath = os.path.join(captures_folder, filename)

    data = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "hands": []
    }

    for hand_number, hand in enumerate(landmarks):

        data["hands"].append({

            "hand_number": hand_number + 1,

            "landmarks": hand

        })

    with open(filepath, "w") as file:

        json.dump(data, file, indent=4)

    print(f"\n✅ Saved: {filepath}")