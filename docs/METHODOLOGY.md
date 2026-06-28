# Methodology

TalentRank OS is a deterministic, evidence-aware ranking engine for AI/ML candidate shortlisting.

## Design Goal

The challenge is not just to find candidates who mention `FAISS`, `RAG`, `embeddings`, or `semantic search`. Strong rankers must separate:

- candidates with production retrieval/ranking experience,
- adjacent hidden-gem candidates with strong search or recommendation evidence,
- keyword-stuffed profiles with little supporting work history,
- senior candidates who are qualified but unavailable or operationally risky.

## Ranking Formula

Each candidate receives a normalized score from these components:

```text
final =
  title_fit
  + production_text_evidence
  + core_skill_strength
  + seniority_fit
  + product_company_fit
  + behavioral_availability
  + assessment_signal
  - trust_risk_penalty
```

The implementation intentionally gives more weight to profile and work-history evidence than to raw skills. This keeps the model robust against candidates who list many AI keywords without matching experience.

## Evidence Signals

Positive evidence includes:

- hybrid retrieval, dense vector retrieval, semantic search, vector search,
- BM25, learning-to-rank, ranking models, ranking layers,
- recommendation systems and recommender platforms,
- recruiter-facing or candidate-JD matching systems,
- offline/online evaluation, A/B testing, NDCG, MRR, MAP,
- production deployment, real users, index refresh, drift handling.

Negative evidence includes:

- pure research with weak applied ranking evidence,
- CV/robotics-heavy profiles without IR/search overlap,
- non-technical profiles with heavy AI keyword stuffing,
- unsupported expert-level skills with little duration,
- career-history and profile-year mismatches.

## Behavioral Signals

The ranker uses Redrob activity signals as first-class ranking inputs:

- last active date,
- open-to-work flag,
- recruiter response rate,
- average response time,
- saved-by-recruiter count,
- interview completion rate,
- offer acceptance rate,
- GitHub activity,
- notice period,
- email/phone/LinkedIn verification,
- location and relocation fit.

These signals help distinguish candidates who are strong on paper from candidates recruiters can realistically move forward.

## Explainability

Reasoning strings are generated from structured candidate facts only. They include:

- current title,
- years of experience,
- top relevant skills,
- country/location fit,
- recent activity and response behavior,
- major concern when present.

No hosted LLM is used during ranking or explanation generation.

## Scalability

The ranker streams the JSONL file line by line and maintains a top-100 heap, so memory use remains stable even for large candidate pools.

