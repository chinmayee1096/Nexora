from .database import Base, engine, SessionLocal
from . import models as m
from .main import register, AuthIn
from sqlalchemy.orm import Session

Base.metadata.create_all(bind=engine)
db=SessionLocal()
try:
    email='demo@nexora.local'
    user=db.query(m.User).filter_by(email=email).first()
    if not user:
        user=m.User(email=email,name='Aarav Demo',password_hash=''); db.add(user); db.flush()
        import os,hashlib
        salt=os.urandom(16); user.password_hash=salt.hex()+':'+hashlib.pbkdf2_hmac('sha256',b'NexoraDemo2026!',salt,120000).hex()
        p=m.CareerProfile(user_id=user.id,headline='Computer Engineering Student | Applied AI',email=email,location='Bengaluru, India',summary='Engineering student building practical machine learning and full stack products.',links={'GitHub':'https://github.com/example','Portfolio':'https://example.com'})
        db.add(p); db.flush()
        for name,cat in [('Python','Programming'),('TypeScript','Programming'),('React','Frontend'),('FastAPI','Backend'),('PostgreSQL','Database'),('Machine Learning','AI/ML')]: db.add(m.SkillRecord(profile_id=p.id,name=name,category=cat,level='Working'))
        db.add(m.EducationRecord(profile_id=p.id,institution='Northstar Institute of Technology',degree='B.E.',field='Computer Engineering',start_date='2023',end_date='2027',details='CGPA 8.7/10 | Data Structures, Machine Learning'))
        for name,desc,tech in [('SignalScope','Built a time-series anomaly detection dashboard for sensor data.','Python, FastAPI, React'),('Campus Cart','Created a campus marketplace with role-based access and search.','TypeScript, React, PostgreSQL'),('Study Lens','Developed a document Q&A prototype with retrieval evaluation.','Python, NLP, embeddings')]: db.add(m.Project(profile_id=p.id,name=name,description=desc,technologies=tech))
        db.add(m.WorkExperience(profile_id=p.id,company='CodenProfit Technologies',title='Software Engineering Intern',start_date='2026-05',end_date='2026-08',description='Supported API development and built internal data quality checks.'))
        for name in ['AWS Cloud Practitioner Essentials','Machine Learning Foundations']: db.add(m.Certification(profile_id=p.id,name=name,issuer='Demo credential - fictional',date='2026'))
        db.add_all([m.Achievement(profile_id=p.id,title='Finalist, Campus Build Sprint',description='Demo achievement; fictional sample record.'),m.Achievement(profile_id=p.id,title='Peer mentor, Code Circle',description='Demo achievement; fictional sample record.')])
        db.commit(); print('Created isolated demo account: demo@nexora.local / NexoraDemo2026!')
    else: print('Demo account already exists; no changes made.')
finally: db.close()
