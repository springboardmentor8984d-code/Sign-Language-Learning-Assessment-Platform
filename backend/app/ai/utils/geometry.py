import math


def euclidean_distance(point1: dict, point2: dict) -> float:
    dx = point1["x"] - point2["x"]
    dy = point1["y"] - point2["y"]
    return round(math.sqrt(dx ** 2 + dy ** 2), 2)


def find_landmark(landmarks: list, landmark_id: int):
    for lm in landmarks:
        if lm["id"] == landmark_id:
            return lm
    return None
