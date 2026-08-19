import sys
import os
import cv2

project_root = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        ".."
    )
)

sys.path.insert(0, project_root)

from backend.app.ai.utils.camera import *

cap = initialize_camera()

if cap is None:
    exit()

while True:

    success, frame = read_frame(cap)

    if not success:
        break

    cv2.imshow("Webcam Feed", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

release_camera(cap)