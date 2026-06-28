.PHONY: validate test package clean

SUBMISSION=submission/team_redrob_submission.csv

validate:
	python3 validate_submission.py $(SUBMISSION)

test:
	python3 -m py_compile rank.py validate_submission.py
	python3 validate_submission.py $(SUBMISSION)

package:
	zip -r redrob_talentrank_submission.zip \
		rank.py \
		validate_submission.py \
		requirements.txt \
		README.md \
		docs \
		assets \
		submission

clean:
	rm -f redrob_talentrank_submission.zip
