"""Lazy CLIP/classifier worker in the existing isolated inference environment."""
import atexit
from app.services.model01_client import Model01Client,ROOT

client=Model01Client(ROOT/'config/model04','model04','04_fabric_classifier.joblib','model04_worker.py','04_class_mapping.json')
atexit.register(client.close)
