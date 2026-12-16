from app.engines import analyze_opportunity, local_suggestion

def test_opportunity_score_is_transparent_and_never_invents():
    result=analyze_opportunity('Python React and PostgreSQL required; communication preferred.', ['Python'], [{'name':'App','technologies':'React'}], [])
    assert result['matched_skills']==['python']
    assert 'react' in result['missing_skills']
    assert result['score'] >= 0 and result['score'] <= 100
    assert 'renormalized' in result['method']

def test_local_ai_fallback_is_editable_plain_suggestion():
    assert local_suggestion('improve','built a dashboard') == 'Built a dashboard.'
