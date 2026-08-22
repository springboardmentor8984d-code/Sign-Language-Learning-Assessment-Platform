import csv
from pathlib import Path
from extract_landmarks import process_image

def build_dataset(dataset_path, output_csv):
    dataset_dir = Path(dataset_path)
    
    # 1. Create the CSV header (x0, y0, z0, ... x20, y20, z20, label)
    header = []
    for i in range(21):
        header.extend([f'x{i}', f'y{i}', f'z{i}'])
    header.append('label')

    successful_extractions = 0
    failed_extractions = 0

    print("Starting dataset building process...")
    
    # 2. Open CSV and start writing
    with open(output_csv, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)

        # 3. Traverse dataset directories
        for class_folder in dataset_dir.iterdir():
            if not class_folder.is_dir():
                continue
            
            label = class_folder.name
            print(f"Processing class: {label}")

            for img_path in class_folder.iterdir():
                # Skip non-image files
                if img_path.suffix.lower() not in ['.jpg', '.jpeg', '.png']:
                    continue

                # 4. Extract landmarks
                features = process_image(img_path)

                if features is not None:
                    # Append the label to the end of the 63 features
                    features.append(label)
                    writer.writerow(features)
                    successful_extractions += 1
                else:
                    failed_extractions += 1

    # 5. Print Summary Statistics (Task 3 requirement)
    total_processed = successful_extractions + failed_extractions
    print("\n--- Preprocessing Complete ---")
    print(f"Total images scanned: {total_processed}")
    print(f"Successful extractions: {successful_extractions}")
    print(f"Failed detections: {failed_extractions}")
    print(f"Dataset saved to: {output_csv}")

if __name__ == "__main__":
    # Adjust this path if your dataset is located elsewhere
    source_dataset = 'datasets/asl_alphabet_train/asl_alphabet_train'
    output_file = 'landmarks.csv'
    
    build_dataset(source_dataset, output_file)