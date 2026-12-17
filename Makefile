# One command per step. Run from the repo root with the venv active
# (or call: make data PYTHON=.venv/bin/python).
# Windows users without make: run the python lines below by hand, in order.

PYTHON ?= python

.PHONY: data analysis poster site app clean

# Download the release and build every shared table in data/processed/
data:
	$(PYTHON) -m src.download
	$(PYTHON) -m src.scope
	$(PYTHON) -m src.positions
	$(PYTHON) -m src.amendments

# Run every notebook in order; figures land in docs/poster/
analysis:
	$(PYTHON) -m jupyter nbconvert --to notebook --execute --inplace notebooks/[0-9]*.ipynb

# The 8 poster charts at A0 print size (after make analysis)
poster:
	$(PYTHON) -m src.poster_figures

# Export the data of the web app (docs/index.html) to docs/site/data.js
site:
	$(PYTHON) -m src.export_site

# Open the web app on http://localhost:8000
app:
	$(PYTHON) -m http.server 8000 --directory docs

# Delete everything that make data builds (data/manual/ is kept)
clean:
	rm -rf data/raw data/processed
