import csv

def normalize_row(row):
    # Separate the 63 numerical features from the string label
    features = list(map(float, row[:-1]))
    label = row[-1]

    # The wrist is always the first landmark (x0, y0, z0)
    wrist_x = features[0]
    wrist_y = features[1]
    wrist_z = features[2]

    normalized_features = []
    
    # 1. Translation: Make all coordinates relative to the wrist
    for i in range(0, len(features), 3):
        nx = features[i] - wrist_x
        ny = features[i+1] - wrist_y
        nz = features[i+2] - wrist_z
        normalized_features.extend([nx, ny, nz])

    # 2. Scaling: Find the maximum absolute value and divide everything by it
    max_val = max(abs(val) for val in normalized_features)
    if max_val > 0:
        normalized_features = [val / max_val for val in normalized_features]

    # Reattach the label at the end
    normalized_features.append(label)
    return normalized_features

def normalize_dataset(input_file, output_file):
    print(f"Reading raw data from {input_file}...")
    
    with open(input_file, 'r') as infile, open(output_file, 'w', newline='') as outfile:
        reader = csv.reader(infile)
        writer = csv.writer(outfile)

        # Keep the exact same header (x0, y0, z0... label)
        header = next(reader)
        writer.writerow(header)

        count = 0
        for row in reader:
            # Safety check: Ensure the row has exactly 63 coordinates + 1 label
            if len(row) != 64:
                continue
                
            norm_row = normalize_row(row)
            writer.writerow(norm_row)
            count += 1

    print(f"Success! Normalized {count} samples.")
    print(f"Saved optimized dataset to: {output_file}")

if __name__ == "__main__":
    # Point this to the CSV file you just generated
    normalize_dataset("landmarks.csv", "normalized_landmarks.csv")