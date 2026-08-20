from backend.app.ai.training.data_loader import DataLoader


loader = DataLoader()

dataset = loader.load_dataset()

X, Y = loader.split_features_labels(dataset)

loader.print_dataset_info(
    dataset,
    X,
    Y
)