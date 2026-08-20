from collections import Counter, deque


class PredictionSmoother:

    def __init__(

        self,

        window_size=5,

        confidence_threshold=0.60,

        stable_count=3

    ):

        self.window_size = window_size

        self.confidence_threshold = (

            confidence_threshold

        )

        self.stable_count = stable_count

        self.predictions = deque(

            maxlen=window_size

        )

    # ==================================================
    # ADD PREDICTION
    # ==================================================

    def add_prediction(

        self,

        prediction,

        confidence

    ):

        # ----------------------------------------------
        # Ignore Invalid Predictions
        # ----------------------------------------------

        if not prediction:

            return

        # ----------------------------------------------
        # Ignore Low Confidence Predictions
        # ----------------------------------------------

        if (

            confidence

            < self.confidence_threshold

        ):

            return

        # ----------------------------------------------
        # Store Prediction
        # ----------------------------------------------

        self.predictions.append(

            prediction.upper()

        )

    # ==================================================
    # GET STABLE PREDICTION
    # ==================================================

    def get_stable_prediction(self):

        # ----------------------------------------------
        # No Valid Predictions
        # ----------------------------------------------

        if not self.predictions:

            return "UNKNOWN"

        # ----------------------------------------------
        # Count Predictions
        # ----------------------------------------------

        counter = Counter(

            self.predictions

        )

        prediction, count = (

            counter.most_common(1)[0]

        )

        # ----------------------------------------------
        # Require Repeated Prediction
        # ----------------------------------------------

        if count >= self.stable_count:

            return prediction

        return "UNKNOWN"

    # ==================================================
    # CLEAR PREDICTIONS
    # ==================================================

    def clear(self):

        self.predictions.clear()