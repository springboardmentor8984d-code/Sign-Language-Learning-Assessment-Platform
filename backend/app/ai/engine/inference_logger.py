import os
import json
from datetime import datetime


class InferenceLogger:

    def __init__(self):

        project_root = os.path.abspath(

            os.path.join(

                os.path.dirname(__file__),

                "../../../../"

            )

        )

        self.log_path = os.path.join(

            project_root,

            "backend",

            "app",

            "ai",

            "data",

            "inference_log.json"

        )

        # ----------------------------------------------
        # CREATE DATA DIRECTORY
        # ----------------------------------------------

        os.makedirs(

            os.path.dirname(

                self.log_path

            ),

            exist_ok=True

        )

        # ----------------------------------------------
        # CREATE EMPTY LOG FILE
        # ----------------------------------------------

        if not os.path.exists(

            self.log_path

        ):

            with open(

                self.log_path,

                "w"

            ) as file:

                json.dump(

                    [],

                    file,

                    indent=4

                )

    # --------------------------------------------------
    # LOG INFERENCE
    # --------------------------------------------------

    def log(

        self,

        gesture,

        confidence,

        model_version,

        inference_time_ms

    ):

        # ----------------------------------------------
        # READ EXISTING LOGS
        # ----------------------------------------------

        try:

            with open(

                self.log_path,

                "r"

            ) as file:

                logs = json.load(

                    file

                )

        except (

            json.JSONDecodeError,

            FileNotFoundError

        ):

            # ------------------------------------------
            # RECOVER CORRUPTED OR EMPTY FILE
            # ------------------------------------------

            logs = []

        # ----------------------------------------------
        # CREATE JSON-SAFE LOG ENTRY
        # ----------------------------------------------

        log_entry = {

            "timestamp":

                datetime.now().isoformat(),

            "gesture":

                str(

                    gesture

                ),

            "confidence":

                float(

                    confidence

                ),

            "model_version":

                str(

                    model_version

                ),

            "inference_time_ms":

                float(

                    inference_time_ms

                )

        }

        # ----------------------------------------------
        # ADD NEW LOG
        # ----------------------------------------------

        logs.append(

            log_entry

        )

        # ----------------------------------------------
        # SAVE LOG
        # ----------------------------------------------

        with open(

            self.log_path,

            "w"

        ) as file:

            json.dump(

                logs,

                file,

                indent=4

            )

        print(

            "\nInference Logged Successfully"

        )

        print(

            self.log_path

        )