import cv2


def initialize_camera():

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():

        print("Camera initialization failed")

        return None

    return cap


def read_frame(cap):

    success, frame = cap.read()

    return success, frame


def release_camera(cap):

    cap.release()

    cv2.destroyAllWindows()