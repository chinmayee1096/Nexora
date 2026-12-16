import os, re, json, base64, hmac, hashlib, time
from datetime import datetime
from jose import jwt, JWTError
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from .database import Base, engine, get_db
from . import models as m
from .engines import analyze_opportunity, local_suggestion
from .exporters import render
from io import BytesIO

Base.metadata.create_all(bind=engine)
app=FastAPI(title='NEXORA API', version='1.0.0', description='Career knowledge, opportunity analysis and document engineering API')
origins=os.getenv('CORS_ORIGINS','http://localhost:5173').split(',')
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=True,allow_methods=['*'],allow_headers=['*'])
security=HTTPBearer(auto_error=False)
SECRET=os.getenv('JWT_SECRET','local-development-change-me')

def token_for(user):
    return jwt.encode({'sub':str(user.id),'exp':int(time.time())+86400},SECRET,algorithm='HS256')
def current_user(creds: HTTPAuthorizationCredentials|None=Depends(security), db:Session=Depends(get_db)):
    if not creds: raise HTTPException(401,'Authentication required')
    try:
        data=jwt.decode(creds.credentials,SECRET,algorithms=['HS256'])
        user=db.get(m.User,int(data['sub']));
        if not user: raise ValueError()
        return user
    except Exception: raise HTTPException(401,'Invalid or expired token')

class AuthIn(BaseModel): name:str=''; email:EmailStr; password:str
class ProfileIn(BaseModel): headline:str=''; email:str=''; phone:str=''; location:str=''; summary:str=''; links:dict={}
class OpportunityIn(BaseModel): role:str; company:str=''; industry:str=''; level:str=''; description:str=''
class DocumentIn(BaseModel): title:str='Untitled'; template:str='swiss'; document_type:str='resume'; opportunity_id:int|None=None; content:dict={}; config:dict={}
class SuggestIn(BaseModel): kind:str; original:str
class AnalyzeTextIn(BaseModel): text:str=''

def profile_json(p):
    return {'id':p.id,'headline':p.headline,'email':p.email,'phone':p.phone,'location':p.location,'summary':p.summary,'links':p.links or {},
      'education':[{'id':x.id,'institution':x.institution,'degree':x.degree,'field':x.field,'start_date':x.start_date,'end_date':x.end_date,'details':x.details,'verified':x.verified} for x in p.education],
      'skills':[{'id':x.id,'name':x.name,'category':x.category,'level':x.level,'verified':x.verified} for x in p.skills],
      'projects':[{'id':x.id,'name':x.name,'description':x.description,'role':x.role,'technologies':x.technologies,'url':x.url,'verified':x.verified} for x in p.projects],
      'experience':[{'id':x.id,'company':x.company,'title':x.title,'start_date':x.start_date,'end_date':x.end_date,'description':x.description,'verified':x.verified} for x in p.experience],
      'certifications':[{'id':x.id,'name':x.name,'issuer':x.issuer,'date':x.date,'url':x.url,'verified':x.verified} for x in p.certifications],
      'achievements':[{'id':x.id,'title':x.title,'description':x.description,'date':x.date,'verified':x.verified} for x in p.achievements]}
def ensure_profile(db,user):
    if not user.profile:
        user.profile=m.CareerProfile(email=user.email); db.add(user.profile); db.commit(); db.refresh(user)
    return user.profile

@app.get('/api/health')
def health(): return {'status':'ok','product':'NEXORA'}
@app.post('/api/auth/register')
def register(data:AuthIn,db:Session=Depends(get_db)):
    email=str(data.email).lower()
    if len(data.password)<8: raise HTTPException(422,'Password must be at least 8 characters')
    if db.query(m.User).filter_by(email=email).first(): raise HTTPException(409,'Email already registered')
    u=m.User(name=data.name or email.split('@')[0],email=email,password_hash=hashlib.pbkdf2_hmac('sha256',data.password.encode(),os.urandom(16),120000).hex())
    # Store salt with digest for self-contained PBKDF2 verification.
    salt=os.urandom(16); u.password_hash=salt.hex()+':'+hashlib.pbkdf2_hmac('sha256',data.password.encode(),salt,120000).hex()
    db.add(u); db.flush(); u.profile=m.CareerProfile(email=email); db.commit(); db.refresh(u)
    return {'access_token':token_for(u),'token_type':'bearer','user':{'id':u.id,'name':u.name,'email':u.email}}
@app.post('/api/auth/login')
def login(data:AuthIn,db:Session=Depends(get_db)):
    u=db.query(m.User).filter_by(email=str(data.email).lower()).first()
    valid=False
    if u:
        try:
            salt,digest=u.password_hash.split(':'); valid=hmac.compare_digest(digest,hashlib.pbkdf2_hmac('sha256',data.password.encode(),bytes.fromhex(salt),120000).hex())
        except Exception: valid=False
    if not valid: raise HTTPException(401,'Incorrect email or password')
    return {'access_token':token_for(u),'token_type':'bearer','user':{'id':u.id,'name':u.name,'email':u.email}}
@app.get('/api/auth/me')
def me(u:m.User=Depends(current_user)): return {'id':u.id,'name':u.name,'email':u.email}

@app.get('/api/career')
def get_career(u:m.User=Depends(current_user),db:Session=Depends(get_db)): return profile_json(ensure_profile(db,u))
@app.put('/api/career')
def put_career(data:ProfileIn,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    p=ensure_profile(db,u)
    for k,v in data.model_dump().items(): setattr(p,k,v)
    db.commit(); db.refresh(p); return profile_json(p)

COLLECTIONS={'education':(m.EducationRecord,{'institution','degree','field','start_date','end_date','details','verified'}),'skills':(m.SkillRecord,{'name','category','level','verified'}),'projects':(m.Project,{'name','description','role','technologies','url','verified'}),'experience':(m.WorkExperience,{'company','title','start_date','end_date','description','verified'}),'certifications':(m.Certification,{'name','issuer','date','url','verified'}),'achievements':(m.Achievement,{'title','description','date','verified'})}
@app.post('/api/career/{kind}',status_code=201)
def add_record(kind:str,payload:dict,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    if kind not in COLLECTIONS: raise HTTPException(404,'Unknown career record type')
    p=ensure_profile(db,u); model,allowed=COLLECTIONS[kind]; record=model(profile_id=p.id,**{k:v for k,v in payload.items() if k in allowed}); db.add(record); db.flush()
    db.add(m.CareerEvidence(profile_id=p.id,kind=kind,record_id=record.id,relates_to='skills' if kind=='projects' else ''))
    if kind=='projects':
        tags=re.split(r'[,;|]',payload.get('technologies',''))
        for tag in {t.strip() for t in tags if t.strip()}: db.add(m.ProjectTechnology(project_id=record.id,name=tag))
    db.commit(); db.refresh(record); return {'id':record.id,**{k:getattr(record,k) for k in allowed}}
@app.put('/api/career/{kind}/{record_id}')
def update_record(kind:str,record_id:int,payload:dict,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    if kind not in COLLECTIONS: raise HTTPException(404,'Unknown career record type')
    p=ensure_profile(db,u); model,allowed=COLLECTIONS[kind]; r=db.query(model).filter_by(id=record_id,profile_id=p.id).first()
    if not r: raise HTTPException(404,'Record not found')
    for k,v in payload.items():
        if k in allowed: setattr(r,k,v)
    if kind=='projects' and 'technologies' in payload:
        db.query(m.ProjectTechnology).filter_by(project_id=r.id).delete()
        for tag in {t.strip() for t in re.split(r'[,;|]',payload.get('technologies','')) if t.strip()}: db.add(m.ProjectTechnology(project_id=r.id,name=tag))
    db.commit(); return {'id':r.id}
@app.delete('/api/career/{kind}/{record_id}',status_code=204)
def delete_record(kind:str,record_id:int,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    if kind not in COLLECTIONS: raise HTTPException(404,'Unknown career record type')
    p=ensure_profile(db,u); model,_=COLLECTIONS[kind]; r=db.query(model).filter_by(id=record_id,profile_id=p.id).first()
    if not r: raise HTTPException(404,'Record not found')
    db.query(m.CareerEvidence).filter_by(profile_id=p.id,kind=kind,record_id=r.id).delete()
    db.delete(r); db.commit()

@app.get('/api/opportunities')
def list_opps(u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    return [{'id':o.id,'role':o.role,'company':o.company,'industry':o.industry,'level':o.level,'description':o.description,'created_at':o.created_at.isoformat()} for o in db.query(m.OpportunityProfile).filter_by(user_id=u.id).order_by(m.OpportunityProfile.created_at.desc()).all()]
@app.post('/api/opportunities',status_code=201)
def create_opp(data:OpportunityIn,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    o=m.OpportunityProfile(user_id=u.id,**data.model_dump()); db.add(o); db.commit(); db.refresh(o); return {'id':o.id,'role':o.role,'company':o.company}
@app.put('/api/opportunities/{oid}')
def update_opp(oid:int,data:OpportunityIn,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    o=db.query(m.OpportunityProfile).filter_by(id=oid,user_id=u.id).first()
    if not o: raise HTTPException(404,'Opportunity not found')
    for k,v in data.model_dump().items(): setattr(o,k,v)
    db.commit(); return {'id':o.id,'role':o.role,'company':o.company}
@app.delete('/api/opportunities/{oid}',status_code=204)
def delete_opp(oid:int,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    o=db.query(m.OpportunityProfile).filter_by(id=oid,user_id=u.id).first()
    if not o: raise HTTPException(404,'Opportunity not found')
    db.delete(o); db.commit()
@app.post('/api/opportunities/{oid}/analyze')
def analyze(oid:int,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    o=db.query(m.OpportunityProfile).filter_by(id=oid,user_id=u.id).first()
    if not o: raise HTTPException(404,'Opportunity not found')
    p=ensure_profile(db,u); result=analyze_opportunity(o.description,[x.name for x in p.skills],[{'name':x.name,'description':x.description,'technologies':x.technologies} for x in p.projects],[{'title':x.title,'description':x.description} for x in p.experience],[{'institution':x.institution,'degree':x.degree,'field':x.field,'details':x.details} for x in p.education])
    db.query(m.JobRequirement).filter_by(opportunity_id=o.id).delete()
    for term in result['technical_requirements']: db.add(m.JobRequirement(opportunity_id=o.id,term=term,kind='technical',matched=term in result['matched_skills']))
    match=m.OpportunityMatch(opportunity_id=o.id,score=result['score'],results=result); db.add(match); db.commit(); return result
@app.get('/api/opportunities/{oid}/results')
def opp_results(oid:int,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    o=db.query(m.OpportunityProfile).filter_by(id=oid,user_id=u.id).first()
    if not o: raise HTTPException(404,'Opportunity not found')
    x=db.query(m.OpportunityMatch).filter_by(opportunity_id=oid).order_by(m.OpportunityMatch.created_at.desc()).first(); return x.results if x else {'score':None,'message':'Analyze this opportunity to see coverage.'}

@app.get('/api/documents')
def list_docs(u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    return [{'id':d.id,'title':d.title,'template':d.template,'document_type':d.document_type,'updated_at':d.updated_at.isoformat()} for d in db.query(m.Document).filter_by(user_id=u.id).order_by(m.Document.updated_at.desc()).all()]
@app.post('/api/documents/generate',status_code=201)
def generate_doc(data:DocumentIn,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    p=ensure_profile(db,u)
    opportunity=None; analysis=None
    if data.opportunity_id:
        opportunity=db.query(m.OpportunityProfile).filter_by(id=data.opportunity_id,user_id=u.id).first()
        if not opportunity: raise HTTPException(404,'Opportunity not found')
        analysis=analyze_opportunity(opportunity.description,[x.name for x in p.skills],[{'name':x.name,'description':x.description,'technologies':x.technologies} for x in p.projects],[{'title':x.title,'description':x.description} for x in p.experience],[{'institution':x.institution,'degree':x.degree,'field':x.field,'details':x.details} for x in p.education])
    matched={x.lower() for x in (analysis or {}).get('matched_skills',[])}
    prioritized_skills=sorted(p.skills,key=lambda x:x.name.lower() not in matched)
    relevant={x.get('name') for x in (analysis or {}).get('relevant_projects',[])}
    prioritized_projects=sorted(p.projects,key=lambda x:x.name not in relevant)
    sections=[{'title':'Professional Summary','body':p.summary,'visible':bool(p.summary)},{'title':'Skills','body':', '.join(s.name for s in prioritized_skills),'visible':bool(p.skills)},{'title':'Experience','body':'\n'.join(f"{x.title} — {x.company}: {x.description}" for x in p.experience),'visible':bool(p.experience)},{'title':'Projects','body':'\n'.join(f"{x.name} — {x.description} ({x.technologies})" for x in prioritized_projects),'visible':bool(p.projects)},{'title':'Education','body':'\n'.join(f"{x.degree}, {x.field} — {x.institution} ({x.end_date})" for x in p.education),'visible':bool(p.education)},{'title':'Certifications & Achievements','body':'\n'.join([f"{x.name} — {x.issuer}" for x in p.certifications]+[x.title for x in p.achievements]),'visible':bool(p.certifications or p.achievements)}]
    content={'name':u.name,'headline':p.headline,'contact':' · '.join(x for x in [p.email,p.phone,p.location,*[str(v) for v in (p.links or {}).values() if v]] if x),'sections':sections}
    content=data.content or content
    d=m.Document(user_id=u.id,opportunity_id=data.opportunity_id,title=data.title,template=data.template,document_type=data.document_type,content={k:v for k,v in content.items() if k!='sections'},config=data.config); db.add(d); db.flush()
    for i,s in enumerate(content.get('sections',[])): db.add(m.DocumentSection(document_id=d.id,title=s.get('title','Section'),body=s.get('body',''),position=i,visible=s.get('visible',True)))
    db.commit(); db.refresh(d); return doc_json(d)
def doc_json(d):
    content=dict(d.content or {}); content['sections']=[{'title':s.title,'body':s.body,'position':s.position,'visible':s.visible} for s in sorted(d.sections,key=lambda s:s.position)]
    return {'id':d.id,'title':d.title,'template':d.template,'document_type':d.document_type,'opportunity_id':d.opportunity_id,'content':content,'config':d.config or {},'updated_at':d.updated_at.isoformat()}
@app.get('/api/documents/{did}')
def get_doc(did:int,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    d=db.query(m.Document).filter_by(id=did,user_id=u.id).first()
    if not d: raise HTTPException(404,'Document not found')
    return doc_json(d)
@app.delete('/api/documents/{did}',status_code=204)
def delete_doc(did:int,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    d=db.query(m.Document).filter_by(id=did,user_id=u.id).first()
    if not d: raise HTTPException(404,'Document not found')
    db.delete(d); db.commit()
@app.put('/api/documents/{did}')
def update_doc(did:int,data:DocumentIn,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    d=db.query(m.Document).filter_by(id=did,user_id=u.id).first()
    if not d: raise HTTPException(404,'Document not found')
    d.title=data.title; d.template=data.template; d.document_type=data.document_type; d.content={k:v for k,v in data.content.items() if k!='sections'}; d.config=data.config
    d.sections.clear()
    for i,s in enumerate(data.content.get('sections',[])): d.sections.append(m.DocumentSection(title=s.get('title','Section'),body=s.get('body',''),position=i,visible=s.get('visible',True)))
    db.commit(); db.refresh(d); return doc_json(d)
@app.post('/api/documents/{did}/versions',status_code=201)
def version(did:int,payload:dict={},u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    d=db.query(m.Document).filter_by(id=did,user_id=u.id).first()
    if not d: raise HTTPException(404,'Document not found')
    v=m.DocumentVersion(document_id=d.id,snapshot=doc_json(d),label=payload.get('label','Snapshot')); db.add(v); db.commit(); return {'id':v.id,'label':v.label,'created_at':v.created_at.isoformat()}
@app.get('/api/documents/{did}/versions')
def versions(did:int,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    d=db.query(m.Document).filter_by(id=did,user_id=u.id).first()
    if not d: raise HTTPException(404,'Document not found')
    return [{'id':v.id,'label':v.label,'created_at':v.created_at.isoformat(),'snapshot':v.snapshot} for v in db.query(m.DocumentVersion).filter_by(document_id=did).order_by(m.DocumentVersion.created_at.desc()).all()]

@app.post('/api/ai/analyze')
def ai_analyze(payload:AnalyzeTextIn,u:m.User=Depends(current_user)):
    text=payload.text; words=text.split(); repeats=[w for w in set(words) if len(w)>4 and words.count(w)>3]
    return {'word_count':len(words),'readability':'Clear' if len(words)<650 else 'Consider shortening','missing_sections':[s for s in ['experience','education','skills','projects'] if s not in text.lower()],'repeated_terms':repeats,'provider':'local deterministic analysis'}
@app.post('/api/ai/suggestions')
def ai_suggestion(data:SuggestIn,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    return ai(data.kind,data,u,db)
@app.post('/api/ai/{kind}')
def ai(kind:str,data:SuggestIn,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    suggestion=local_suggestion(kind,data.original); provider='local deterministic fallback'
    # A remote provider is deliberately opt-in; never claim success on failure.
    if os.getenv('AI_PROVIDER','local').lower()=='gemini' and os.getenv('GEMINI_API_KEY'):
        try:
            import urllib.request
            model=os.getenv('GEMINI_MODEL','gemini-2.0-flash'); url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={os.environ['GEMINI_API_KEY']}"
            body=json.dumps({'contents':[{'parts':[{'text':f"Improve this {kind} without adding facts. Return only the suggestion. Text: {data.original}"}]}]}).encode()
            req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json'}); response=json.loads(urllib.request.urlopen(req,timeout=15).read()); suggestion=response['candidates'][0]['content']['parts'][0]['text']; provider='Gemini'
        except Exception: provider='local fallback after provider error'
    row=m.AISuggestion(user_id=u.id,kind=kind,original=data.original,suggestion=suggestion,provider=provider); db.add(row); db.commit(); return {'id':row.id,'original':data.original,'suggestion':suggestion,'provider':provider,'requires_approval':True}
@app.post('/api/ai/suggestions/{sid}/approve')
def approve_ai_suggestion(sid:int,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.query(m.AISuggestion).filter_by(id=sid,user_id=u.id).first()
    if not row: raise HTTPException(404,'Suggestion not found')
    row.approved=True; db.commit(); return {'id':row.id,'approved':True}
@app.post('/api/export/{did}/{fmt}')
def export_doc(did:int,fmt:str,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    if fmt not in ('pdf','docx','txt','html'): raise HTTPException(422,'Format must be pdf, docx, txt, or html')
    d=db.query(m.Document).filter_by(id=did,user_id=u.id).first()
    if not d: raise HTTPException(404,'Document not found')
    data,mime,ext=render(d,u.profile,fmt); page_count=1
    try:
        if fmt=='pdf':
            from pypdf import PdfReader
            page_count=len(PdfReader(BytesIO(data)).pages)
            if not data.startswith(b'%PDF') or page_count<1: raise ValueError('Invalid PDF output')
        elif fmt=='docx':
            import zipfile
            with zipfile.ZipFile(BytesIO(data)) as archive:
                if archive.testzip() is not None or 'word/document.xml' not in archive.namelist(): raise ValueError('Invalid DOCX output')
        elif not data.strip(): raise ValueError('Empty document output')
    except Exception as exc: raise HTTPException(500,f'Export validation failed: {exc}')
    db.add(m.ExportHistory(document_id=d.id,format=fmt,status=f'passed · {page_count} page')); db.commit()
    headers={'Content-Disposition':f'attachment; filename="nexora-{d.id}.{ext}"','X-NEXORA-Validation':'passed','X-NEXORA-Page-Size':'A4','X-NEXORA-Page-Count':str(page_count)}
    return StreamingResponse(BytesIO(data),media_type=mime,headers=headers)
@app.get('/api/export/{did}/history')
def export_history(did:int,u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    if not db.query(m.Document).filter_by(id=did,user_id=u.id).first(): raise HTTPException(404,'Document not found')
    return [{'format':x.format,'status':x.status,'created_at':x.created_at.isoformat()} for x in db.query(m.ExportHistory).filter_by(document_id=did).order_by(m.ExportHistory.created_at.desc()).all()]

@app.get('/api/workspace')
def workspace(u:m.User=Depends(current_user),db:Session=Depends(get_db)):
    p=ensure_profile(db,u); docs=db.query(m.Document).filter_by(user_id=u.id).count(); opps=db.query(m.OpportunityProfile).filter_by(user_id=u.id).count()
    fields=[p.headline,p.email,p.summary]; count=sum(bool(x) for x in fields)+sum(bool(getattr(p,x)) for x in ['education','skills','projects','experience']); total=3+len(p.education)+len(p.skills)+len(p.projects)+len(p.experience)
    recent_opportunities=[]
    for o in db.query(m.OpportunityProfile).filter_by(user_id=u.id).order_by(m.OpportunityProfile.created_at.desc()).limit(5):
        match=db.query(m.OpportunityMatch).filter_by(opportunity_id=o.id).order_by(m.OpportunityMatch.created_at.desc()).first()
        result=match.results if match else {}
        recent_opportunities.append({'id':o.id,'role':o.role,'company':o.company,'score':result.get('score'),'matched_skills':result.get('matched_skills',[]),'missing_skills':result.get('missing_skills',[]),'updated_at':match.created_at.isoformat() if match else o.created_at.isoformat()})
    recent_ai=[{'kind':s.kind,'provider':s.provider,'approved':s.approved} for s in db.query(m.AISuggestion).filter_by(user_id=u.id).order_by(m.AISuggestion.id.desc()).limit(3)]
    return {'completion':round(100*count/max(total,1)),'documents':docs,'opportunities':opps,'skills':len(p.skills),'recent_documents':[{'id':d.id,'title':d.title,'template':d.template} for d in db.query(m.Document).filter_by(user_id=u.id).order_by(m.Document.updated_at.desc()).limit(5)],'recent_opportunities':recent_opportunities,'recent_ai_suggestions':recent_ai}
