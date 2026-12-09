.PHONY: install test eval eval-bedrock eval-offline deploy

install:
	python -m pip install -e ".[dev]"

test:
	python -m pytest -q

eval-offline:   ## harness smoke test, no API calls
	python -m evals.run_eval --provider reference

eval:           ## benchmark on the Claude API (needs `ant auth login` or ANTHROPIC_API_KEY)
	python -m evals.run_eval --provider anthropic --model $${MODEL_ID:-claude-opus-5-5} --update-readme

eval-bedrock:   ## same benchmark on Amazon Bedrock (needs AWS credentials with Bedrock access)
	python -m evals.run_eval --provider bedrock --model $${MODEL_ID:-us.anthropic.claude-haiku-4-5-20251001-v1:0} --update-readme

deploy:
	sam build -t infra/template.yaml && sam deploy --guided
