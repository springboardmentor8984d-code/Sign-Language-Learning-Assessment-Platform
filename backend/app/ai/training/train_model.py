import os
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

from backend.app.ai.training.data_loader import DataLoader
from backend.app.ai.training.label_encoder import GestureLabelEncoder


class ModelTrainer:

    def __init__(self):

        self.loader = DataLoader()
        self.encoder = GestureLabelEncoder()

        project_root = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__),
                "../../../../"
            )
        )

        self.model_path = os.path.join(
            project_root,
            "backend",
            "app",
            "ai",
            "models",
            "gesture_model.pkl"
        )

    def prepare_dataset(self):

        dataset = self.loader.load_dataset()

        X, Y = self.loader.split_features_labels(dataset)

        encoded_labels = self.encoder.encode_labels(Y)

        self.encoder.save_mapping()

        return X, encoded_labels

    def split_dataset(self):

        X, Y = self.prepare_dataset()

        X_train, X_test, Y_train, Y_test = train_test_split(

            X,
            Y,

            test_size=0.20,

            random_state=42,

            stratify=Y

        )

        return X_train, X_test, Y_train, Y_test

    def train(self):

        X_train, X_test, Y_train, Y_test = self.split_dataset()

        print("\nTraining Random Forest...")
        print("-" * 50)

        model = RandomForestClassifier(

            random_state=42

        )

        model.fit(

            X_train,

            Y_train

        )

        train_predictions = model.predict(X_train)

        test_predictions = model.predict(X_test)

        train_accuracy = accuracy_score(

            Y_train,

            train_predictions

        )

        test_accuracy = accuracy_score(

            Y_test,

            test_predictions

        )

        print(f"Training Accuracy : {train_accuracy:.4f}")

        print(f"Testing Accuracy  : {test_accuracy:.4f}")

        joblib.dump(

            model,

            self.model_path

        )

        print("\nModel Saved Successfully")

        print(self.model_path)

        return model