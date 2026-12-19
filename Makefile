# make test           checks the model: its form and its conformance suite.
# make test DOC=f     also checks the document f, such as a write-up.
DOC ?=

.PHONY: test
test:
	uv run --frozen python reference/check.py $(DOC)
