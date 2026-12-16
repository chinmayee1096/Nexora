import os
os.environ['DATABASE_URL']='sqlite:///./test_nexora.db'
from fastapi.testclient import TestClient
from app.main import app
from uuid import uuid4
from io import BytesIO
from zipfile import ZipFile
from pypdf import PdfReader

def test_health_and_complete_document_flow():
    client=TestClient(app)
    assert client.get('/api/health').json()['status']=='ok'
    assert client.get('/api/career').status_code==401
    email=f"nexora-{uuid4().hex[:8]}@example.com"
    registered=client.post('/api/auth/register',json={'name':'Test Engineer','email':email,'password':'SafePass-2026!'})
    assert registered.status_code==200
    client.headers['Authorization']='Bearer '+registered.json()['access_token']
    assert client.get('/api/auth/me').json()['email']==email
    assert client.put('/api/career',json={'headline':'Computer engineering student','email':email,'links':{'GitHub':'https://github.com/nexora-demo'}}).status_code==200
    suggestion=client.post('/api/ai/suggestions',json={'kind':'summary','original':'Student studying computer engineering.'})
    assert suggestion.status_code==200 and suggestion.json()['requires_approval'] is True
    assert client.post(f"/api/ai/suggestions/{suggestion.json()['id']}/approve").json()['approved'] is True
    assert client.post('/api/career/skills',json={'name':'Python','category':'Programming','level':'Working'}).status_code==201
    assert client.post('/api/career/projects',json={'name':'Evidence project','description':'A real test example','technologies':'Python'}).status_code==201
    opportunity=client.post('/api/opportunities',json={'role':'Engineer','company':'Example','description':'Python and React required'}).json()
    analysis=client.post(f"/api/opportunities/{opportunity['id']}/analyze")
    assert analysis.status_code==200 and 'python' in analysis.json()['matched_skills']
    generated=client.post('/api/documents/generate',json={'title':'Engineer Resume','template':'swiss','opportunity_id':opportunity['id']})
    assert generated.status_code==201
    doc=generated.json(); assert doc['content']['sections']
    assert client.post(f"/api/documents/{doc['id']}/versions",json={'label':'Before edits'}).status_code==201
    assert len(client.get(f"/api/documents/{doc['id']}/versions").json())==1
    files={}
    for fmt in ['pdf','docx','txt','html']:
        exported=client.post(f"/api/export/{doc['id']}/{fmt}")
        assert exported.status_code==200 and len(exported.content)>30
        assert exported.headers['x-nexora-validation']=='passed'
        files[fmt]=exported.content
    assert b'href="https://github.com/nexora-demo"' in files['html']
    assert any(ann.get('/Subtype')=='/Link' for page in PdfReader(BytesIO(files['pdf'])).pages for ann in page.get('/Annots',[]))
    with ZipFile(BytesIO(files['docx'])) as archive:
        assert b'https://github.com/nexora-demo' in archive.read('word/_rels/document.xml.rels')
    assert client.get('/api/export/99999/history').status_code==404
    other=client.post('/api/auth/register',json={'name':'Other User','email':f"other-{uuid4().hex[:8]}@example.com",'password':'OtherPass-2026!'}).json()
    client.headers['Authorization']='Bearer '+other['access_token']
    assert client.get(f"/api/documents/{doc['id']}").status_code==404
