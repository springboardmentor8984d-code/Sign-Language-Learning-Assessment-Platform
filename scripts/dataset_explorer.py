import os
import pandas as pd

# -----------------------------
# Project Root
# -----------------------------
project_root = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        ".."
    )
)

# -----------------------------
# Dataset Path
# -----------------------------
dataset_path = os.path.join(
    project_root,
    "datasets",
    "asl_alphabet",
    "asl_alphabet_train"
)

# -----------------------------
# Check Dataset Exists
# -----------------------------
if not os.path.exists(dataset_path):

    print("Dataset not found.")
    print(dataset_path)
    exit()

classes = []
image_counts = []

total_images = 0

# -----------------------------
# Read Class Folders
# -----------------------------
for folder in sorted(os.listdir(dataset_path)):

    folder_path = os.path.join(dataset_path, folder)

    if os.path.isdir(folder_path):

        count = 0

        for file in os.listdir(folder_path):

            if file.lower().endswith((".jpg", ".jpeg", ".png")):

                count += 1

        classes.append(folder)
        image_counts.append(count)

        total_images += count

# -----------------------------
# Display Report
# -----------------------------
print()

print("=" * 60)
print("ASL ALPHABET DATASET REPORT")
print("=" * 60)

print(f"Total Classes : {len(classes)}")
print(f"Total Images  : {total_images}")

print()

print("Images Per Class")
print("-" * 60)

for cls, count in zip(classes, image_counts):

    print(f"{cls:<15} {count}")

largest_index = image_counts.index(max(image_counts))
smallest_index = image_counts.index(min(image_counts))

print()

print("=" * 60)

print(
    f"Largest Class  : {classes[largest_index]} ({image_counts[largest_index]} images)"
)

print(
    f"Smallest Class : {classes[smallest_index]} ({image_counts[smallest_index]} images)"
)

print("=" * 60)

# -----------------------------
# Export CSV
# -----------------------------
df = pd.DataFrame({

    "Class": classes,
    "Images": image_counts

})

csv_path = os.path.join(

    project_root,
    "dataset_statistics.csv"

)

df.to_csv(csv_path, index=False)

print()
print("CSV File Generated Successfully.")
print(csv_path)