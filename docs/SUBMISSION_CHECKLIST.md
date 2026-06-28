# Submission Checklist

- Platform upload file: `submission/team_redrob_submission.xlsx`
- CSV mirror: `submission/team_redrob_submission.csv`
- Ranker: `rank.py`
- Validator: `validate_submission.py`
- Requirements: `requirements.txt`
- Pitch deck: `docs/TalentRank_OS_Submission.pptx`
- Pipeline diagram: `assets/talentrank_full_pipeline.png`

Verified:

- CSV has exactly 100 data rows.
- Header is `candidate_id,rank,score,reasoning`.
- Candidate IDs are unique and match `CAND_XXXXXXX`.
- Ranks are exactly 1 through 100.
- Scores are non-increasing by rank.
- Reasoning is present for every candidate.
