"""Frozen Model 03B uses the existing isolated CPU worker transport."""
import atexit
from app.services.model01_client import Model01Client,ROOT

client=Model01Client(ROOT/'config/model03','model03','03_damage_detection.pt','model03_worker.py','03_class_mapping.json')
atexit.register(client.close)
