# One command per step, run from the root of the repository. `make` alone lists them.
# The project's virtual environment is used when there is one (.venv), no need to activate it.
# Without make (Windows): run the python lines below by hand, in the same order.

PYTHON ?= $(firstword $(wildcard .venv/bin/python .venv/Scripts/python.exe) python)

.DEFAULT_GOAL := help
.PHONY: help all data analysis poster site test app clean

help:       ## List the commands
	@grep -E '^[a-z]+: .*##|^[a-z]+:  +##' $(MAKEFILE_LIST) | sed -E 's/^([a-z]+):.*## */\1|/' | awk -F'|' '{printf "  make %-10s %s\n", $$1, $$2}'

all: data analysis poster site test   ## Rebuild everything from zero, then check it

data:       ## Download the votes and build the tables in data/processed/
	$(PYTHON) -m src.download
	$(PYTHON) -m src.scope
	$(PYTHON) -m src.positions
	$(PYTHON) -m src.amendments

analysis:   ## Run the four notebooks (charts go to docs/poster/)
	$(PYTHON) -m jupyter nbconvert --to notebook --execute --inplace notebooks/[0-9]*.ipynb

poster:     ## Draw the poster charts at print size (docs/poster/a0/)
	$(PYTHON) -m src.poster_figures

site:       ## Write the numbers of the web app (docs/site/data.js)
	$(PYTHON) -m src.export_site

test:       ## Check the rules and every published number
	$(PYTHON) -m pytest -q

app:        ## Open the web app on http://localhost:8000
	$(PYTHON) -m http.server 8000 --directory docs

clean:      ## Delete the downloaded and built data (data/manual/ is kept)
	rm -rf data/raw data/processed
