#!/usr/bin/env python3
import argparse, csv, json, math, re
from datetime import date, datetime
from pathlib import Path

TODAY = date(2026, 6, 1)  # dataset reference; avoids future-date dependency

SERVICE_COMPANIES = {"TCS","Infosys","Wipro","Accenture","Cognizant","Capgemini","HCL","Tech Mahindra","Mphasis","Mindtree"}
PRODUCTISH_INDUSTRIES = {"Software","SaaS","AI/ML","E-commerce","Fintech","Food Delivery","Gaming","EdTech","AdTech","Transportation","Internet","Media","Consumer Electronics","HealthTech","HealthTech AI","Conversational AI","Voice AI","Insurance Tech"}
PREFERRED_CITIES = ["Pune","Noida","Delhi","Gurgaon","Hyderabad","Bangalore","Mumbai"]

TITLE_WEIGHT = {
    "Senior AI Engineer": 1.00,
    "Lead AI Engineer": 0.97,
    "Staff Machine Learning Engineer": 0.95,
    "Senior Machine Learning Engineer": 0.94,
    "Senior NLP Engineer": 0.92,
    "Senior Applied Scientist": 0.88,
    "Recommendation Systems Engineer": 0.86,
    "Search Engineer": 0.86,
    "AI Engineer": 0.80,
    "Applied ML Engineer": 0.78,
    "Machine Learning Engineer": 0.76,
    "Senior Data Scientist": 0.72,
    "NLP Engineer": 0.72,
    "Senior Software Engineer (ML)": 0.68,
    "ML Engineer": 0.58,
    "AI Research Engineer": 0.48,
    "Data Scientist": 0.45,
    "Data Engineer": 0.30,
    "Senior Data Engineer": 0.34,
    "Backend Engineer": 0.28,
    "Analytics Engineer": 0.25,
    "Senior Software Engineer": 0.32,
    "Software Engineer": 0.22,
}

CORE_SKILLS = {
    "Python": 2.0, "Information Retrieval": 3.0, "Semantic Search": 3.0, "Vector Search": 2.8,
    "Embeddings": 2.8, "Sentence Transformers": 2.6, "Learning to Rank": 3.2,
    "Recommendation Systems": 2.8, "BM25": 2.6, "FAISS": 2.5, "Pinecone": 2.1,
    "Qdrant": 2.1, "Milvus": 2.0, "Weaviate": 2.0, "OpenSearch": 1.9,
    "Elasticsearch": 1.8, "pgvector": 1.8, "RAG": 1.5, "NLP": 1.7,
    "Machine Learning": 1.6, "MLOps": 1.4, "MLflow": 1.2, "Kubeflow": 1.2,
    "Fine-tuning LLMs": 1.1, "LoRA": 0.8, "QLoRA": 0.8, "Hugging Face Transformers": 1.1,
    "scikit-learn": 0.9, "PyTorch": 0.9, "TensorFlow": 0.7, "BentoML": 0.9,
    "Haystack": 1.3, "LlamaIndex": 0.8,
}
PROF = {"beginner": 0.25, "intermediate": 0.55, "advanced": 0.82, "expert": 1.0}

POSITIVE_PATTERNS = [
    (r"hybrid retrieval", 5.0), (r"dense vector", 3.0), (r"embedding-based retrieval", 4.0),
    (r"semantic search", 3.6), (r"vector search", 3.2), (r"bm25", 2.3),
    (r"learning-to-rank", 4.0), (r"ranking model", 3.2), (r"ranking layer", 3.2),
    (r"recommendation system", 3.0), (r"recommender", 2.6), (r"retrieval", 2.4),
    (r"search product", 2.8), (r"recruiter-facing", 3.5), (r"candidate-jd", 4.0),
    (r"offline/online evaluation", 4.0), (r"a/b test", 2.5), (r"a/b testing", 2.5),
    (r"ndcg", 3.5), (r"mrr", 3.2), (r"map", 1.8), (r"evaluation framework", 3.0),
    (r"drift", 2.0), (r"index refresh", 2.5), (r"production", 1.4), (r"shipped", 1.5),
    (r"real users", 1.5), (r"xgboost", 1.3), (r"lightgbm", 1.3), (r"feature engineering", 1.2),
]
NEGATIVE_PATTERNS = [
    (r"pure research", 4.0), (r"research-only", 4.0), (r"computer vision", 1.4),
    (r"speech", 0.9), (r"robotics", 2.0), (r"marketing manager", 2.5),
    (r"graphic designer", 2.5), (r"content writer", 2.5), (r"recent .*langchain", 1.8),
    (r"tutorial", 1.8), (r"dashboarding/analytics", 0.7),
]


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))

def parse_date(s):
    try: return datetime.strptime(s, "%Y-%m-%d").date()
    except Exception: return None

def norm_log(x, cap):
    return clamp(math.log1p(max(0, x))/math.log1p(cap))

def candidate_text(c):
    p=c.get('profile',{})
    parts=[p.get('headline',''), p.get('summary',''), p.get('current_title',''), p.get('current_industry','')]
    for h in c.get('career_history',[]):
        parts.extend([h.get('title',''), h.get('industry',''), h.get('description',''), h.get('company','')])
    for ed in c.get('education',[]): parts.extend([ed.get('degree',''), ed.get('field_of_study',''), ed.get('institution','')])
    return "\n".join(str(x) for x in parts if x)

def skill_features(c):
    total=0.0; names=[]; expert_core=0; assessed=0; assessed_quality=0.0
    assess = c.get('redrob_signals',{}).get('skill_assessment_scores',{}) or {}
    for s in c.get('skills',[]):
        name=s.get('name','')
        if name in CORE_SKILLS:
            w=CORE_SKILLS[name]
            pf=PROF.get(s.get('proficiency','beginner'),0.3)
            dur=clamp((s.get('duration_months') or 0)/48.0, 0.15, 1.15)
            end=clamp(math.log1p(s.get('endorsements',0))/math.log1p(80),0.4,1.1)
            val=w*(0.45*pf + 0.35*dur + 0.20*end)
            if name in assess:
                val *= (1.0 + 0.25*clamp((assess[name]-50)/50, -0.4, 1))
                assessed += 1; assessed_quality += assess[name]
            total += val
            names.append(name)
            if s.get('proficiency')=='expert': expert_core += 1
    return clamp(total/28.0), names, expert_core, assessed, (assessed_quality/assessed if assessed else 0)

def text_score(text):
    t=text.lower(); score=0.0
    # Fast substring scoring; patterns are literal terms in this challenge data.
    for pat,w in POSITIVE_PATTERNS:
        key = pat.replace('\\', '')
        n = t.count(key)
        if n: score += w*min(n,3)
    neg=0.0
    for pat,w in NEGATIVE_PATTERNS:
        key = pat.replace('.*', ' ').replace('\\', '')
        # For simple negative flags, exact substring is enough and much faster.
        if key in t or (pat == r"recent .*langchain" and 'recent' in t and 'langchain' in t): neg += w
    return clamp(score/38.0), clamp(neg/8.0)

def years_score(y):
    if 5 <= y <= 9: return 1.0
    if 4 <= y < 5: return 0.78 + 0.22*(y-4)
    if 9 < y <= 11: return 0.88
    if 3 <= y < 4: return 0.45 + 0.25*(y-3)
    if 11 < y <= 14: return 0.65
    return 0.25

def product_score(c):
    hist=c.get('career_history',[])
    inds=[h.get('industry','') for h in hist]
    comps=[h.get('company','') for h in hist]
    product=sum(1 for i in inds if i in PRODUCTISH_INDUSTRIES)
    services=sum(1 for co in comps if co in SERVICE_COMPANIES)
    pure_services = hist and services == len(hist)
    ai_company = any(i in {"AI/ML","Conversational AI","Voice AI","AI Services","HealthTech AI"} for i in inds)
    big_product = any(co in {"Google","Microsoft","Apple","Netflix","Uber","Flipkart","Swiggy","Zomato","Meesho","PhonePe","Razorpay","Dream11","Freshworks","Zoho","Paytm","InMobi","Nykaa"} for co in comps)
    s = 0.25 + 0.45*clamp(product/max(1,len(hist))) + (0.18 if ai_company else 0) + (0.12 if big_product else 0)
    if pure_services: s -= 0.45
    return clamp(s), pure_services

def behavior_score(c):
    sig=c.get('redrob_signals',{})
    last=parse_date(sig.get('last_active_date',''))
    days=(TODAY-last).days if last else 365
    recency=clamp(1-days/180)
    openw=1.0 if sig.get('open_to_work_flag') else 0.35
    resp=clamp(sig.get('recruiter_response_rate',0))
    rt=clamp(1-(sig.get('avg_response_time_hours',168)/168.0))
    saved=norm_log(sig.get('saved_by_recruiters_30d',0),80)
    views=norm_log(sig.get('profile_views_received_30d',0),250)
    apps=norm_log(sig.get('applications_submitted_30d',0),20)
    interview=clamp(sig.get('interview_completion_rate',0))
    offer=sig.get('offer_acceptance_rate',-1)
    offer=0.45 if offer == -1 else clamp(offer)
    github=sig.get('github_activity_score',-1)
    github=0.25 if github < 0 else github/100.0
    notice=sig.get('notice_period_days',180)
    notice_s=1.0 if notice<=30 else 0.8 if notice<=45 else 0.62 if notice<=60 else 0.38 if notice<=90 else 0.18 if notice<=120 else 0.05
    verify=(0.34*bool(sig.get('verified_email'))+0.33*bool(sig.get('verified_phone'))+0.33*bool(sig.get('linkedin_connected')))
    loc=0.0
    p=c.get('profile',{})
    if p.get('country')=='India': loc+=0.45
    if any(city.lower() in p.get('location','').lower() for city in PREFERRED_CITIES): loc+=0.35
    if sig.get('willing_to_relocate'): loc+=0.2
    elif sig.get('preferred_work_mode') in ('hybrid','flexible'): loc+=0.1
    loc=clamp(loc)
    return (0.16*recency + 0.12*openw + 0.15*resp + 0.08*rt + 0.08*saved + 0.05*views + 0.04*apps +
            0.09*interview + 0.06*offer + 0.07*github + 0.05*notice_s + 0.03*verify + 0.02*loc), {
        'recency':recency,'open':openw,'resp':resp,'rt':rt,'saved':saved,'github':github,'notice_s':notice_s,'loc':loc,'interview':interview,'offer':offer}

def risk_penalty(c, core_names):
    p=c.get('profile',{}); hist=c.get('career_history',[]); text=candidate_text(c)
    risk=0.0; flags=[]
    y=p.get('years_of_experience',0) or 0
    months=sum(h.get('duration_months') or 0 for h in hist)
    if abs(months/12.0 - y) > 1.75:
        risk += 0.18; flags.append('experience timeline mismatch')
    # Summary often contains the generated exact YoE; catch major mismatches.
    m=re.search(r"(\d+(?:\.\d+)?)\s+years of experience", text.lower())
    if m and abs(float(m.group(1))-y)>1.25:
        risk += 0.12; flags.append('summary/profile years mismatch')
    expert_low=sum(1 for s in c.get('skills',[]) if s.get('proficiency')=='expert' and (s.get('duration_months') or 0)<6)
    if expert_low>=3:
        risk += 0.18; flags.append('too many unsupported expert skills')
    if len(core_names)>=9 and p.get('current_title') not in TITLE_WEIGHT:
        risk += 0.22; flags.append('keyword-stuffed non-ML profile')
    if p.get('current_title') in {'Marketing Manager','HR Manager','Graphic Designer','Content Writer','Sales Executive','Accountant','Civil Engineer','Mechanical Engineer','Customer Support','Operations Manager','Project Manager','Business Analyst'} and len(core_names)>=5:
        risk += 0.35; flags.append('non-technical keyword stuffer')
    if p.get('current_title') in {'Computer Vision Engineer'} and not any(x in core_names for x in ['Information Retrieval','Semantic Search','Embeddings','Recommendation Systems','Learning to Rank']):
        risk += 0.18; flags.append('CV-heavy without IR')
    return clamp(risk,0,0.65), flags

def score_candidate(c):
    p=c.get('profile',{})
    title=p.get('current_title','')
    title_s=TITLE_WEIGHT.get(title,0.02)
    skill_s, core_names, expert_core, assessed, assess_avg = skill_features(c)
    yval=p.get('years_of_experience',0) or 0
    yr=years_score(yval)
    prod, pure_services=product_score(c)
    beh, bparts=behavior_score(c)

    # Cheap prefilter: the generated pool is 100K and most non-technical profiles
    # contain random AI keywords. Avoid full text scans unless the static signals
    # suggest a plausible JD match.
    potentially_relevant = (
        title_s >= 0.22 or
        ('Engineer' in title or 'Scientist' in title or 'Data' in title or 'ML' in title or 'AI' in title) or
        (skill_s >= 0.34 and prod >= 0.45)
    )
    if potentially_relevant:
        text = candidate_text(c)
        tscore, neg = text_score(text)
        risk, flags = risk_penalty(c, core_names)
    else:
        tscore, neg = 0.0, 0.0
        risk, flags = risk_penalty(c, core_names) if skill_s >= 0.45 else (0.25, ['non-technical or weak profile'])

    # Explicit JD disqualifiers/penalties
    if pure_services: risk += 0.18; flags.append('services-only career')
    if title == 'AI Research Engineer' and tscore < 0.45: risk += 0.18; flags.append('research leaning')
    if yval < 4.0: risk += 0.10; flags.append('below senior range')
    if yval > 11.5: risk += 0.08; flags.append('above target range')
    if neg>0.15: risk += 0.12*neg

    # More weight on profile evidence than keyword skills, because JD warns against skill stuffing.
    raw = (0.21*title_s + 0.24*tscore + 0.17*skill_s + 0.13*yr + 0.10*prod + 0.12*beh + 0.03*clamp(assess_avg/100.0 if assessed else 0))
    final = clamp(raw - clamp(risk,0,0.85)*0.55)
    return final, {'title_s':title_s,'text_s':tscore,'skill_s':skill_s,'years_s':yr,'prod_s':prod,'beh_s':beh,'core_names':core_names,'risk':risk,'flags':flags,'bparts':bparts,'assessed':assessed,'assess_avg':assess_avg}

def reason(c, f, score):
    p=c['profile']; sig=c['redrob_signals']; title=p['current_title']; y=p['years_of_experience']
    core=f['core_names']
    top=[]
    for pref in ['Information Retrieval','Semantic Search','Learning to Rank','Recommendation Systems','Embeddings','Sentence Transformers','FAISS','Pinecone','Qdrant','OpenSearch','Elasticsearch','Python','RAG','MLOps']:
        if pref in core and pref not in top: top.append(pref)
        if len(top)>=4: break
    skill_txt = ', '.join(top[:4]) if top else 'adjacent ML/search skills'
    locnote = 'India-based' if p.get('country')=='India' else p.get('country','international')
    beh=[]
    if sig.get('open_to_work_flag'): beh.append('open to work')
    if sig.get('last_active_date'): beh.append('active '+sig.get('last_active_date'))
    beh.append(f"{sig.get('recruiter_response_rate',0):.2f} recruiter response")
    if sig.get('notice_period_days',180)<=45: beh.append(f"{sig.get('notice_period_days')}d notice")
    beh_txt=', '.join(beh[:3])
    concern=''
    if f['flags']:
        concern=' Concern: '+f['flags'][0]+'.'
    elif sig.get('notice_period_days',0)>=90:
        concern=f" Concern: {sig.get('notice_period_days')}d notice period."
    elif not sig.get('willing_to_relocate') and not any(city.lower() in p.get('location','').lower() for city in PREFERRED_CITIES):
        concern=' Concern: relocation signal is weaker.'
    return (f"{title} with {y:.1f} yrs; evidence for {skill_txt} matches the JD's production retrieval/ranking focus. "
            f"{locnote}, {beh_txt}; score {score:.3f}.{concern}")[:450]

def rank(candidates_path, out_path):
    import heapq
    heap=[]
    with open(candidates_path,'r',encoding='utf-8') as f:
        for line in f:
            if not line.strip(): continue
            c=json.loads(line)
            s, feats=score_candidate(c)
            cid=c['candidate_id']
            item=(s, cid, c, feats)
            if len(heap)<100:
                heapq.heappush(heap, item)
            else:
                # Keep only the 100 highest scoring candidates. For equal scores, lower candidate_id wins.
                worst=heap[0]
                if s>worst[0] or (s==worst[0] and cid<worst[1]):
                    heapq.heapreplace(heap, item)
    top=sorted(heap, key=lambda x:(-x[0], x[1]))
    with open(out_path,'w',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['candidate_id','rank','score','reasoning'])
        prev=None
        for i,(s,cid,c,feats) in enumerate(top,1):
            score=max(0.000001, round(s,6))
            if prev is not None and score>prev:
                score=prev
            prev=score
            w.writerow([cid,i,f"{score:.6f}",reason(c,feats,score)])
    return top

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--candidates', default='/mnt/data/candidates.jsonl')
    ap.add_argument('--out', default='/mnt/data/submission.csv')
    args=ap.parse_args()
    rank(args.candidates,args.out)
    print(f"Wrote {args.out}")

if __name__=='__main__':
    main()
