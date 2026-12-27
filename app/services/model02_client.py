"""Model 02B shares the isolated CPU environment and worker transport."""
import atexit
from app.services.model01_client import Model01Client, ROOT

client = Model01Client(ROOT / 'config/model02', 'model02',
    '02_essential_landmarks.pt', 'model02_worker.py', 'pose_schema.json')
atexit.register(client.close)
