import cv2


class Camera:
    """Thin, reusable wrapper around cv2.VideoCapture."""

    def __init__(self, source: int = 0):
        self.cap = cv2.VideoCapture(source)
        self.opened = self.cap.isOpened()
        if not self.opened:
            print(f"Warning: could not open camera source {source}.")

    def is_opened(self) -> bool:
        return self.opened

    def get_frame(self):
        if not self.opened:
            return None
        success, frame = self.cap.read()
        if not success:
            return None
        return frame

    def release(self):
        if self.cap is not None:
            self.cap.release()
        self.opened = False
