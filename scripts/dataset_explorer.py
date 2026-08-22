from pathlib import Path

# The path based on your folder structure in the image
# Using Path automatically handles Windows vs Linux slash directions
dataset_path = Path('datasets/asl_alphabet_train/asl_alphabet_train')

def count_dataset_images(base_path):
    if not base_path.exists():
        print(f"Error: The path '{base_path}' does not exist. Check your working directory.")
        return

    # Define what files to count (ignoring hidden system files)
    valid_extensions = {'.jpg', '.jpeg', '.png'}
    
    total_images = 0
    class_counts = {}
    
    # Iterate through the subfolders (A, B, C... del, nothing, space)
    for class_folder in base_path.iterdir():
        if class_folder.is_dir():
            # Count files matching the image extensions
            image_count = sum(
                1 for item in class_folder.iterdir()
                if item.is_file() and item.suffix.lower() in valid_extensions
            )
            class_counts[class_folder.name] = image_count
            total_images += image_count
            
    # Display the results
    print("Dataset Summary")
    print("-" * 30)
    print(f"Total Classes Found: {len(class_counts)}")
    print(f"Total Images: {total_images}")
    print("-" * 30)
    
    # Optional: Print count for each class
    for class_name, count in sorted(class_counts.items()):
        print(f"Class '{class_name}': {count} images")

# Execute the function
count_dataset_images(dataset_path)