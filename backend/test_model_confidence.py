import os
import pandas as pd

from backend.app.ai.engine.model_manager import ModelManager


def main():

    print("\nLoading Test Dataset...")
    print("-" * 50)

    test_path = os.path.join(

        "backend",
        "app",
        "ai",
        "data",
        "test.csv"

    )

    test_df = pd.read_csv(test_path)

    print(
        f"Test Samples: {len(test_df)}"
    )

    print("\nLoading Model...")
    print("-" * 50)

    model_manager = ModelManager()

    model = model_manager.load_model()

    print(
        f"Model Version: "
        f"{model_manager.get_model_version()}"
    )

    # -----------------------------------------
    # Select First 10 A Samples
    # -----------------------------------------

    a_samples = test_df[

        test_df["label"] == "A"

    ].head(10)

    features = a_samples.drop(

        columns=["label"]

    )

    labels = a_samples["label"]

    # -----------------------------------------
    # Predictions
    # -----------------------------------------

    predictions = model.predict(

        features

    )

    probabilities = model.predict_proba(

        features

    )

    print("\nPredictions")
    print("-" * 50)

    for index in range(len(a_samples)):

        predicted = predictions[index]

        confidence = probabilities[index].max()

        actual = labels.iloc[index]

        print(

            f"Actual: {actual} | "

            f"Predicted: {predicted} | "

            f"Confidence: {confidence:.4f}"

        )


if __name__ == "__main__":

    main()