import cv2
import sys

def load_and_display(image_path):
    img = cv2.imread(image_path)
    if img is None:
        print("Error: Could not read image.")
        return

    height, width, channels = img.shape
    print(f"Height: {height}")
    print(f"Width: {width}")
    print(f"Channels: {channels}")
    print(f"Image Size: {img.size} bytes")

    cv2.imshow("Image Loader", img)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

if __name__ == "__main__":
    # Replace with an actual path from your dataset
    load_and_display("datasets/asl_alphabet_train/asl_alphabet_train/A/A1.jpg")