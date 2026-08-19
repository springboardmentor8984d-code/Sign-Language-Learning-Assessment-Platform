from backend.app.ai.training.data_loader import DataLoader
from backend.app.ai.training.label_encoder import GestureLabelEncoder

loader = DataLoader()

dataset = loader.load_dataset()

X, Y = loader.split_features_labels(dataset)

encoder = GestureLabelEncoder()

encoded_labels = encoder.encode_labels(Y)

mapping = encoder.save_mapping()

encoder.print_mapping(mapping)

print("\nFirst 20 Encoded Labels")
print(encoded_labels[:20])