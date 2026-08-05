.PHONY: test check package smoke-install benchmark clean install-dev preflight

preflight:
	@PYTHONPATH=src python3 -c "import pexpect" 2>/dev/null || { echo "ERROR: 'pexpect' is not installed: run 'make install-dev' to install dev deps (otherwise the shell integration tests are silently skipped)."; exit 1; }

test: preflight
	PYTHONPATH=src python3 -m unittest discover -s tests -v

check: test
	python3 -m compileall -q src tests
	bash -n install.sh
	bash -n uninstall.sh
	bash -n scripts/install.sh
	bash -n scripts/uninstall.sh
	bash -n scripts/smoke_install.sh
	PYTHONPATH=src python3 -m bashmind.cli init bash | bash -n

package:
	rm -rf build dist src/*.egg-info
	python3 -m pip wheel --no-build-isolation --no-deps . -w dist

smoke-install: package
	./scripts/smoke_install.sh

benchmark:
	PYTHONPATH=src python3 scripts/benchmark_local.py

clean:
	rm -rf build dist src/*.egg-info
	find . -type d -name __pycache__ -prune -exec rm -rf {} +

install-dev:
	python3 -m pip install -e '.[dev]'
