.PHONY: test check install-dev

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

check: test
	python3 -m compileall -q src
	bash -n install.sh
	bash -n uninstall.sh
	bash -n scripts/install.sh
	bash -n scripts/uninstall.sh

install-dev:
	python3 -m pip install -e .
