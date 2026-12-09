.PHONY: install test eval eval-offline deploy

install:
	python -m pip install -e ".[dev]"

test:
	python -m pytest -q

eval-offline:   ## harness smoke test, no API calls
	python -m evals.run_eval --provider reference

eval:           ## real benchmark on Bedrock (uses your AWS credentials, costs a few cents)
	python -m evals.run_eval --provider bedrock --model $${MODEL_ID:-us.anthropic.claude-haiku-4-5-20251001-v1:0} --update-readme

deploy:
	sam build -t infra/template.yaml && sam deploy --guided
