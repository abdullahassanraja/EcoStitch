from fastapi.testclient import TestClient
from app.main import app
from app.services import local_store, auth_service


def authenticated_client():
    with local_store.connection() as db:
        db.execute('INSERT OR IGNORE INTO users VALUES (?,?,?,?,?,?)',('local','fixture@example.test','Test user',None,None,local_store.now()))
    token=auth_service.issue_session('local')
    return TestClient(app,headers={'Authorization':'Bearer '+token})


def confirm_garment_fixture(client, garment, include_measurements=True, include_damage=True, include_fabric=True):
    """Seed the newly required review step for existing downstream regression fixtures."""
    import io
    import numpy as np
    from PIL import Image
    from unittest.mock import patch
    from app.services import segmentation
    record = local_store.get_garment_by_id(garment['id'])
    image = Image.open(io.BytesIO(local_store.download_garment_image(record['image_url']))).convert('RGBA')
    mask = np.asarray(image.getchannel('A')) > 0
    categories={'t_shirt':'short_sleeve_top','sweater':'long_sleeve_top','pants':'trousers','jeans':'trousers','maxi_dress':'sleeved_dress'}
    category=categories[record['garment_type']]
    metadata=dict(category=category,confidence=1.,method='synthetic_test_fixture',strategy='auto',
        review_reasons=[],requires_confirmation=True,fallback=False,**segmentation.geometry(mask))
    with patch('app.services.segmentation.predict',return_value=(metadata,segmentation.images(image.convert('RGB'),mask),None)):
        response=client.post(f"/garments/{record['id']}/segmentation/predict",json={})
    if response.status_code!=200:raise AssertionError(response.text)
    response=client.post(f"/garments/{record['id']}/segmentation/confirm",json={
        'prediction_id':response.json()['prediction']['id'],'category':category})
    if response.status_code!=200:raise AssertionError(response.text)
    if include_measurements: confirm_measurement_fixture(client, record['id'], include_damage, include_fabric)
    return response.json()


def uploaded_confirmed_fixture(client, garment_type='t_shirt', include_measurements=True, include_damage=True, include_fabric=True):
    import base64,io
    from PIL import Image
    image=io.BytesIO();Image.new('RGB',(40,60),'blue').save(image,format='PNG')
    response=client.post('/local/garments',json={'image_data':base64.b64encode(image.getvalue()).decode(),
        'garment_type':garment_type,'size_label':'M'})
    if response.status_code!=201:raise AssertionError(response.text)
    garment=response.json();confirm_garment_fixture(client,garment,include_measurements,include_damage,include_fabric)
    return garment


def confirm_measurement_fixture(client, garment_id, include_damage=True, include_fabric=True):
    from unittest.mock import patch
    url=f'/garments/{garment_id}/measurements'
    with patch('app.services.model02_client.client.predict',side_effect=RuntimeError('synthetic fixture uses geometric anchors')):
        response=client.post(url+'/predict',json={})
    if response.status_code!=200:raise AssertionError(response.text)
    prediction=response.json()['prediction']
    response=client.post(url+'/confirm',json=dict(prediction_id=prediction['id'],points=prediction['points'],mode='quick'))
    if response.status_code!=200:raise AssertionError(response.text)
    if include_damage: confirm_damage_fixture(client,garment_id,include_fabric)
    return response.json()


def confirm_damage_fixture(client,garment_id,include_fabric=True):
    from unittest.mock import patch
    from PIL import Image
    import io
    garment=local_store.get_garment_by_id(garment_id)
    photo=Image.open(io.BytesIO(local_store.download_garment_image(garment['image_url'])))
    url=f'/garments/{garment_id}/damage'
    with patch('app.services.model03_client.client.predict',return_value=dict(width=photo.width,height=photo.height,masks={},detections=[])):
        response=client.post(url+'/predict',json={})
    if response.status_code!=200:raise AssertionError(response.text)
    response=client.post(url+'/confirm',json=dict(prediction_id=response.json()['prediction']['id'],masks={},clearance_cm=0,review_acknowledged=True))
    if response.status_code!=200:raise AssertionError(response.text)
    if include_fabric: confirm_fabric_fixture(client,garment_id)
    return response.json()


def confirm_fabric_fixture(client,garment_id):
    from unittest.mock import patch
    url=f'/garments/{garment_id}/fabric'
    with patch('app.services.model04_client.client.predict',side_effect=RuntimeError('synthetic fixture uses manual unknown fabric')):
        response=client.post(url+'/predict',json={})
    if response.status_code!=200:raise AssertionError(response.text)
    response=client.post(url+'/confirm',json=dict(prediction_id=response.json()['prediction']['id'],selection='unknown',review_acknowledged=True))
    if response.status_code!=200:raise AssertionError(response.text)
    confirm_panel_fixture(client,garment_id)
    return response.json()


def confirm_panel_fixture(client,garment_id):
    """Exercise the explicit new review gate for existing downstream fixtures."""
    response=client.post('/generate-panels',json={'garment_id':garment_id})
    if response.status_code!=200:raise AssertionError(response.text)
    url=f'/garments/{garment_id}/panels'
    value=client.get(url).json()
    response=client.post(url+'/confirm',json=dict(prediction_id=value['prediction']['id'],review_acknowledged=True,
        expected_confirmation_id=value['confirmed']['id'] if value['confirmed'] else None))
    if response.status_code!=200:raise AssertionError(response.text)
    return response.json()
