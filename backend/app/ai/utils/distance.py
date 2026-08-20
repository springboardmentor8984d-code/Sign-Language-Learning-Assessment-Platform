import math


def calculate_distance(point1, point2):
    """
    Calculate Euclidean distance between two landmarks.
    """

    x1 = point1["x"]
    y1 = point1["y"]
    z1 = point1["z"]

    x2 = point2["x"]
    y2 = point2["y"]
    z2 = point2["z"]

    distance = math.sqrt(
        (x2 - x1) ** 2 +
        (y2 - y1) ** 2 +
        (z2 - z1) ** 2
    )

    return distance