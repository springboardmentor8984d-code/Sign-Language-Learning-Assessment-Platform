from backend.app.ai.training.train_model import ModelTrainer

trainer = ModelTrainer()

X_train, X_test, Y_train, Y_test = trainer.split_dataset()