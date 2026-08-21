"""
dataset_utils.py
------------------
Shared helpers for locating the ASL dataset and its class folders,
regardless of the exact folder layout on disk. Used by
dataset_explorer.py, extract_landmarks.py, and dataset_builder.py so
this logic lives in exactly one place (per the "move repeated code
into utility functions" refactoring task).
"""

from pathlib import Path

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}


def find_datasets_dir(start: Path) -> Path:
    current = start.resolve()
    for parent in [current] + list(current.parents):
        candidate = parent / "datasets"
        if candidate.is_dir():
            return candidate
    raise FileNotFoundError(
        "Could not locate a 'datasets' folder by walking up from the "
        f"script location ({start}). Pass --datasets-dir explicitly."
    )


def _dir_has_images(d: Path) -> bool:
    try:
        return any(f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS for f in d.iterdir())
    except PermissionError:
        return False


def find_class_root(datasets_dir: Path, max_depth: int = 3):
    """
    Auto-detects where the actual class folders live, regardless of the
    exact dataset layout (datasets/asl_alphabet/<class>/, nested
    asl_alphabet_train/ wrappers, or classes directly under datasets/
    like datasets/A-samples/). Scores every directory by how many of
    its immediate subfolders contain images, and returns the best one.
    """
    best_root = None
    best_score = 0

    def scan(d: Path, depth: int):
        nonlocal best_root, best_score
        if depth > max_depth or not d.is_dir():
            return
        try:
            subdirs = [p for p in d.iterdir() if p.is_dir()]
        except PermissionError:
            return

        score = sum(1 for sd in subdirs if _dir_has_images(sd))
        if score > best_score:
            best_score = score
            best_root = d

        if score < 5:
            for sd in subdirs:
                scan(sd, depth + 1)

    scan(datasets_dir, 0)
    return best_root if best_score > 0 else None


def clean_label(folder_name: str) -> str:
    """Strips common non-label suffixes like '-samples' or '_samples'."""
    for suffix in ("-samples", "_samples", "-sample", "_sample"):
        if folder_name.lower().endswith(suffix):
            return folder_name[: -len(suffix)]
    return folder_name


def list_class_dirs(datasets_dir: Path):
    """Returns (class_root, [class_dir, ...]) sorted alphabetically by cleaned label."""
    class_root = find_class_root(datasets_dir)
    if class_root is None:
        raise FileNotFoundError(
            f"Could not auto-detect ASL class folders under: {datasets_dir}\n"
            "Expected something like datasets/A-samples/, datasets/B-samples/, ... "
            "or datasets/asl_alphabet/A/, datasets/asl_alphabet/B/, ..."
        )
    class_dirs = sorted(
        [p for p in class_root.iterdir() if p.is_dir() and _dir_has_images(p)],
        key=lambda p: clean_label(p.name).lower(),
    )
    if not class_dirs:
        raise FileNotFoundError(f"No class folders with images found under: {class_root}")
    return class_root, class_dirs
