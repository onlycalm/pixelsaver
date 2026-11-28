.PHONY: test demo screenshots clean

test:
	sh tests/run_tests.sh

demo:
	vim -Nu tests/demo.vimrc

screenshots:
	python3 tests/render_screenshots.py

clean:
	rm -f tests/out.txt tests/result.txt doc/tags
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
