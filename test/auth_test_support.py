from fastapi.testclient import TestClient
from app.main import app
from app.services import local_store, auth_service


def authenticated_client():
    with local_store.connection() as db:
        db.execute('INSERT OR IGNORE INTO users VALUES (?,?,?,?,?,?)',('local','fixture@example.test','Test user',None,None,local_store.now()))
    token=auth_service.issue_session('local')
    return TestClient(app,headers={'Authorization':'Bearer '+token})
