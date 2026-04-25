VENV_PYTHON?=./.venv/bin/python
VENV_PIP?=./.venv/bin/pip
PYTHONPATH_DATA=PYTHONPATH=python
OUT_ROOT?=data
SYMBOL?=IBM
START_DATE?=
END_DATE?=
OUTPUTSIZE?=compact

.PHONY: data-setup data-ingest-alpha-vantage data-layout ui-setup ui-run ui-dev

ui-setup:
	@test -x "$(VENV_PYTHON)" || python3 -m venv .venv
	$(VENV_PIP) install -U pip
	$(VENV_PIP) install -e '.[ui]'
	cargo build --manifest-path rust/Cargo.toml -p dex-editor-core

data-setup:
	@test -x "$(VENV_PYTHON)" || python3 -m venv .venv
	$(VENV_PIP) install -U pip
	$(VENV_PIP) install -e '.[data]'

data-layout:
	mkdir -p data/raw data/bronze data/silver data/features

data-ingest-alpha-vantage:
	@test -x "$(VENV_PYTHON)" || (echo "Missing $(VENV_PYTHON). Run 'make data-setup' first." && exit 1)
	$(PYTHONPATH_DATA) $(VENV_PYTHON) -m dex_data.cli ingest-alpha-vantage \
		--symbol $(SYMBOL) \
		--out-root $(OUT_ROOT) \
		$(if $(START_DATE),--start-date $(START_DATE),) \
		$(if $(END_DATE),--end-date $(END_DATE),) \
		--outputsize $(OUTPUTSIZE)

ui-run:
	@test -x "$(VENV_PYTHON)" || (echo "Missing $(VENV_PYTHON). Run 'make ui-setup' first." && exit 1)
	@test -x "./rust/target/debug/dex-editor-core" || (echo "Missing rust/target/debug/dex-editor-core. Run 'make ui-setup' first." && exit 1)
	PYTHONPATH=python $(VENV_PYTHON) -m dex_ui.app --repo-root .

ui-dev: ui-run
