import os
import time
import joblib
import tracemalloc
import pandas as pd

# --------------------------------------------------
# Project Paths
# --------------------------------------------------

PROJECT_ROOT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "../../../../../"
    )
)

DATA_PATH = os.path.join(
    PROJECT_ROOT,
    "backend",
    "app",
    "ai",
    "data"
)

MODEL_PATH = os.path.join(
    PROJECT_ROOT,
    "backend",
    "app",
    "ai",
    "models",
    "gesture_model.pkl"
)

TEST_CSV = os.path.join(
    DATA_PATH,
    "test.csv"
)

REPORT_PATH = os.path.join(
    DATA_PATH,
    "benchmark_report.md"
)


# --------------------------------------------------
# Benchmark
# --------------------------------------------------

class InferenceBenchmark:

    def __init__(self):

        self.model = None
        self.test_df = None
        self.X_test = None

    # --------------------------------------------------

    def load_resources(self):

        print("\nLoading Model...")
        print("-" * 50)

        self.model = joblib.load(MODEL_PATH)

        print("Model Loaded Successfully")

        print("\nLoading Test Dataset...")
        print("-" * 50)

        self.test_df = pd.read_csv(TEST_CSV)

        self.X_test = self.test_df.drop(
            "label",
            axis=1
        )

        print("Dataset Loaded Successfully")
        print(f"Testing Samples : {len(self.X_test)}")

    # --------------------------------------------------

    def benchmark(self):

        print("\nRunning Benchmark...")
        print("-" * 50)

        tracemalloc.start()

        start_time = time.perf_counter()

        predictions = self.model.predict(
            self.X_test
        )

        end_time = time.perf_counter()

        current_memory, peak_memory = tracemalloc.get_traced_memory()

        tracemalloc.stop()

        total_time = end_time - start_time

        total_predictions = len(predictions)

        average_time_ms = (
            total_time / total_predictions
        ) * 1000

        throughput = (
            total_predictions / total_time
        )

        model_size_mb = (
            os.path.getsize(MODEL_PATH)
            / (1024 * 1024)
        )

        peak_memory_mb = (
            peak_memory
            / (1024 * 1024)
        )

        print(f"Average Inference Time : {average_time_ms:.6f} ms")
        print(f"Throughput             : {throughput:.2f} predictions/sec")
        print(f"Peak Memory Usage      : {peak_memory_mb:.2f} MB")
        print(f"Model Size             : {model_size_mb:.2f} MB")

        with open(
            REPORT_PATH,
            "w",
            encoding="utf-8"
        ) as file:

            file.write("# Benchmark Report\n\n")

            file.write(
                f"**Average inference time:** {average_time_ms:.6f} ms\n\n"
            )

            file.write(
                f"**Throughput:** {throughput:.2f} predictions/sec\n\n"
            )

            file.write(
                f"**Peak memory usage:** {peak_memory_mb:.2f} MB\n\n"
            )

            file.write(
                f"**Model file size:** {model_size_mb:.2f} MB\n\n"
            )

            file.write("## Conclusion\n\n")

            if average_time_ms < 10:

                file.write(
                    "The model is suitable for real-time webcam-based sign recognition because the average inference time is very low, allowing fast gesture prediction.\n"
                )

            else:

                file.write(
                    "The model may require optimization before deployment in a real-time webcam application.\n"
                )

        print("\nBenchmark Report Saved")
        print(REPORT_PATH)

    # --------------------------------------------------

    def run(self):

        self.load_resources()

        self.benchmark()


# --------------------------------------------------
# Main
# --------------------------------------------------

if __name__ == "__main__":

    benchmark = InferenceBenchmark()

    benchmark.run()