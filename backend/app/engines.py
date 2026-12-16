import re, os
from collections import Counter

STOP = set('the and for with from have that this are will your our you their using build into about role team work experience skills required preferred ability strong more years'.split())
TECH = set('python javascript typescript react node fastapi django flask sql postgresql mysql sqlite mongodb aws azure gcp docker kubernetes git linux pandas pytorch tensorflow scikit-learn machine-learning data-analysis html css java c++'.split())

def analyze_opportunity(description: str, skills: list[str], projects: list[dict], experience: list[dict], education: list[dict] | None = None):
    words = [w.lower().strip('.,:;()[]{}') for w in re.findall(r"[A-Za-z][A-Za-z0-9+#.-]{1,}", description)]
    counts = Counter(w for w in words if w not in STOP)
    technical = sorted({w for w in words if w in TECH} | {w for w in words if w in {s.lower() for s in skills}})
    keywords = [w for w, _ in counts.most_common(12)]
    preferred = [w for w in ('communication','leadership','collaboration','agile','problem-solving') if w in words]
    edu = [w for w in ('bachelor','master','degree','computer-science','engineering','b.tech','b.e.') if w in words]
    own = {s.lower() for s in skills}
    matched = [s for s in technical if s.lower() in own]
    missing = [s for s in technical if s.lower() not in own]
    evidence = (' '.join([str(p.get('name',''))+' '+str(p.get('technologies',''))+' '+str(p.get('description','')) for p in projects] + [str(x.get('title',''))+' '+str(x.get('description','')) for x in experience])+' '+' '.join(skills)).lower()
    education_evidence=' '.join(str(v) for row in (education or []) for v in row.values()).lower()
    matched_education=[term for term in edu if term.replace('-',' ') in education_evidence or term in education_evidence]
    missing_education=[term for term in edu if term not in matched_education]
    relevant = [p for p in projects if any(t.lower() in evidence for t in technical) and any(t.lower() in (str(p.get('name',''))+' '+str(p.get('technologies',''))+' '+str(p.get('description',''))).lower() for t in technical)]
    relevant_experience=any(any(t.lower() in (str(x.get('title',''))+' '+str(x.get('description',''))).lower() for t in technical) for x in experience)
    exp_hit = bool(experience)
    # Weight technical coverage 55%, evidence 25%, preferred terminology 20%, normalize only categories present.
    components = []
    if technical: components.append((0.55, len(matched)/len(technical)))
    evidence_parts=[]
    if edu: evidence_parts.append(len(matched_education)/len(edu))
    if experience or projects: evidence_parts.append(1.0 if relevant_experience or relevant else 0.0)
    if evidence_parts: components.append((0.25,sum(evidence_parts)/len(evidence_parts)))
    if preferred: components.append((0.20, sum(p in evidence for p in preferred)/len(preferred)))
    score = round(100*sum(w*v for w,v in components)/sum(w for w,_ in components)) if components else 0
    return {'score':score,'matched_skills':matched,'missing_skills':missing,'technical_requirements':technical,'keywords':keywords,'preferred_terms':preferred,'education_terms':edu,'matched_education':matched_education,'missing_education':missing_education,'relevant_projects':relevant,'relevant_experience':relevant_experience,'experience_evidence':exp_hit,'weights':{ 'technical':55,'evidence':25,'preferred':20 }, 'method':'Technical skills 55%, education and career evidence 25%, preferred terms 20%; absent categories are omitted and remaining weights renormalized.'}

def local_suggestion(kind: str, original: str):
    text = original.strip()
    if not text: return ''
    if kind == 'summary': return re.sub(r'\s+',' ',text).strip().rstrip('.') + ('.' if text and not text.endswith(('.', '!', '?')) else '')
    if kind in ('improve','project','achievement'):
        return text[0].upper() + text[1:].rstrip('. ') + ('.' if not text.endswith('.') else '')
    return text
