# make test        runs every test; live model calls skip without OPENROUTER_API_KEY.
# make test-fast   runs the offline tests only.

.PHONY: test test-fast
test:
	uv run --frozen pytest

test-fast:
	uv run --frozen pytest -m "not live"
