# TalentRank OS

Evidence-aware candidate ranking system for the Redrob Senior AI Engineer hiring challenge.

TalentRank OS ranks candidates by proven role fit instead of raw keyword overlap. It combines role, retrieval/ranking evidence, skill depth, career trajectory, behavioral availability, and anti-gaming checks into a deterministic CPU-only ranker with recruiter-readable explanations.

![TalentRank OS pipeline](assets/talentrank_full_pipeline.png)

## What Makes It Different

- **Evidence-first scoring**: skills matter most when supported by work history, project language, production retrieval/ranking signals, and evaluation terms.
- **Hybrid fit model**: combines title fit, semantic search/recommendation evidence, core skill strength, seniority, product-company context, behavioral availability, and trust penalties.
- **Anti-keyword-stuffing layer**: penalizes unsupported expert claims, non-technical profiles with dense AI keywords, timeline mismatches, and weak seniority alignment.
- **Recruiter-ready output**: every shortlisted candidate includes a concise explanation using only candidate facts and Redrob activity signals.
- **Submission-safe runtime**: pure Python standard library, deterministic output, no hosted APIs, no network calls, no GPU.

## Repository Layout

```text
.
├── rank.py                                  # Deterministic ranking engine
├── validate_submission.py                   # CSV structure validator
├── requirements.txt                         # No third-party dependencies
├── submission/team_redrob_submission.xlsx   # Platform upload file
├── submission/team_redrob_submission.csv    # CSV mirror of final ranked output
├── assets/talentrank_full_pipeline.png      # Architecture diagram
├── docs/TalentRank_OS_Submission.pptx       # Pitch deck
├── docs/METHODOLOGY.md                      # Ranking design notes
└── Makefile                                 # Convenience commands
```

## Quick Start

Validate the final submitted CSV:

```bash
make validate
```

Run the ranker on a candidate JSONL file:

```bash
python3 rank.py --candidates ./candidates.jsonl --out ./submission.csv
```

Compile-check the Python files:

```bash
make test
```

## Output Format

The submitted CSV follows the challenge format exactly:

```text
candidate_id,rank,score,reasoning
```

Current validated artifacts:

- `submission/team_redrob_submission.xlsx`
- `submission/team_redrob_submission.csv`
- exactly 100 candidates
- ranks 1 through 100
- unique `CAND_XXXXXXX` candidate IDs
- non-increasing scores
- non-empty recruiter-facing reasoning for every row

## Scoring Signals

TalentRank OS uses six interpretable signal families:

1. **Role and seniority fit** for senior AI, ML, search, recommendation, NLP, applied scientist, and adjacent engineering profiles.
2. **Production retrieval/ranking evidence** including semantic search, vector search, BM25, learning-to-rank, NDCG/MRR/MAP, A/B tests, and production deployment language.
3. **Core skill strength** across Python, IR, embeddings, FAISS, Pinecone, Qdrant, OpenSearch, Elasticsearch, RAG, MLOps, and related ML tooling.
4. **Career context** that favors product and AI-heavy environments while discounting services-only or weakly aligned histories.
5. **Behavioral availability** from activity recency, open-to-work flag, response rate, response time, notice period, recruiter saves, and verification signals.
6. **Trust and anti-gaming penalties** for keyword stuffing, unsupported expert skills, profile-year inconsistencies, and non-technical AI buzzword profiles.

## Validation

The final CSV was validated with:

```bash
python3 validate_submission.py submission/team_redrob_submission.csv
```

Expected result:

```text
Submission is valid.
```

## Runtime

The ranker is designed for large JSONL pools and keeps only the top 100 candidates in memory with a heap. On the provided 100,000-candidate pool, the approach completed locally on CPU in roughly 20-22 seconds using the Python standard library only.
