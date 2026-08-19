import os
import joblib


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = os.path.abspath(

    os.path.join(

        os.path.dirname(__file__),

        "../../../.."

    )

)


MODEL_PATH = os.path.join(

    PROJECT_ROOT,

    "backend",

    "app",

    "ai",

    "models",

    "gesture_model.pkl"

)


# --------------------------------------------------
# MODEL MANAGER
# --------------------------------------------------

class ModelManager:

    def __init__(self):

        self.model = None

        self.model_version = "1.0.0"

    # --------------------------------------------------
    # LOAD MODEL
    # --------------------------------------------------

    def load_model(self):

        if self.model is None:

            self.model = joblib.load(

                MODEL_PATH

            )

        return self.model

    # --------------------------------------------------
    # GET MODEL VERSION
    # --------------------------------------------------

    def get_model_version(self):

        return self.model_version