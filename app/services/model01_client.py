"""Keep the isolated inference process alive; the API never imports Torch."""
import atexit
import hashlib
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
from threading import Lock, Thread
from app.services.inference_budget import HEAVY_LOCK,WORKERS

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / 'config/model01'


def frozen_config():
    return json.loads((CONFIG_DIR / 'inference_config.json').read_text())


def classes():
    return json.loads((CONFIG_DIR / 'class_mapping.json').read_text())['shape_names']


class Model01Client:
    def __init__(self, config_dir=CONFIG_DIR, model_name='model01',
                 weight_name='01_garment_segmentation.pt', worker='model01_worker.py',
                 mapping='class_mapping.json'):
        self.config_dir, self.model_name = config_dir, model_name
        self.weight_name, self.worker, self.mapping = weight_name, worker, mapping
        self.process = None
        self.lock = Lock()
        self.responses = Queue()
        self.log = None
        WORKERS.add(self)

    def close(self):
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
            self.process = None
        if self.log is not None:
            self.log.close(); self.log = None

    def start(self):
        prefix = 'ECOSTITCH_' + self.model_name.upper()
        weights = Path(os.getenv(prefix + '_WEIGHTS', str(ROOT / 'models' / self.model_name / self.weight_name)))
        python = Path(os.getenv(prefix + '_PYTHON', str(ROOT / '.venv-model01' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python'))))
        if not weights.is_file() or not python.is_file():
            raise RuntimeError('Model 01 weights or inference environment are unavailable')
        config = json.loads((self.config_dir / 'inference_config.json').read_text())
        if hashlib.sha256(weights.read_bytes()).hexdigest() != config['weights_sha256']:
            raise RuntimeError('Model 01 weight checksum mismatch')
        log_path = ROOT / 'docs/runtime' / (self.model_name + '-worker.log')
        log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log = log_path.open('a', encoding='utf8')
        self.responses = Queue()
        self.process = subprocess.Popen([str(python), '-u', str(ROOT / 'scripts' / self.worker),
            '--weights', str(weights), '--config', str(self.config_dir / 'inference_config.json'),
            '--mapping', str(self.config_dir / self.mapping)], cwd=ROOT,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log,
            text=True, encoding='utf8', bufsize=1,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        process, responses = self.process, self.responses
        def read_responses():
            for line in process.stdout:
                responses.put(line)
            responses.put(None)
        Thread(target=read_responses, daemon=True).start()

    def predict(self, image, strategy='auto'):
        with HEAVY_LOCK,self.lock:
            if self.process is None or self.process.poll() is not None:
                self.close(); self.start()
            try:
                self.process.stdin.write(json.dumps({'image': str(image), 'strategy': strategy}) + '\n')
                self.process.stdin.flush()
                line = self.responses.get(timeout=120)
                if line is None:
                    raise RuntimeError('Model 01 worker stopped')
                result = json.loads(line)
                if 'error' in result:
                    raise RuntimeError(result['error'])
                return result
            except (OSError, Empty, ValueError) as exc:
                self.close()
                raise RuntimeError('Model 01 inference failed or timed out') from exc


client = Model01Client()
atexit.register(client.close)
