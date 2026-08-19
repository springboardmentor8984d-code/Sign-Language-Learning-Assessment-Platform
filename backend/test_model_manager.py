from backend.app.ai.engine.model_manager import ModelManager

manager = ModelManager()

model = manager.load_model()

print(type(model))

print(manager.get_model_version())