# Pipeline entry points. Run `make help` for a list.
#
# BACKEND=ours (the default) uses the from-scratch NumPy code in src/nsch_subtypes/
# and writes to results/. BACKEND=reference uses StepMix / SciPy / scikit-learn
# and writes to results_reference/, as the check on our code.

PY      ?= uv run python
BACKEND ?= ours
# Use the same backend-specific result folders as sweep_k.sh.
FIT_RESULTS = $(if $(filter reference,$(BACKEND)),results_reference,results)
STARTS  ?= 20
NBOOT   ?= 200
KS      ?= 4 5 6 7 8
K       ?= 4
JOBS    ?= 2

.PHONY: help all download fit sweep choose calibrate outcomes mixture figures site-data compare overview paper class-paper verify verify-full test smoke lint clean

help:
	@echo "make test       unit tests on synthetic data (under a minute)"
	@echo "make verify     check the paper's main simulation with separate code (about a minute; verify/README.md)"
	@echo "make verify-full  repeat all analyses of Figure 4 from the saved models (hours; JOBS=$(JOBS) at a time)"
	@echo "make smoke      run every pipeline step once at tiny settings (about 5 minutes)"
	@echo "make fit        step 3: latent class models K=1..8 into results/"
	@echo "make sweep      steps 4 to 17 at K in KS ($(KS)) and the figures (hours; mostly bootstrap)"
	@echo "make choose     step 13 only: apply the K rule to the bootstraps on file"
	@echo "make calibrate  steps 14 and 15 only: shape, stability and replication checks on simulated data (about an hour; step 15 at K=$(K))"
	@echo "make outcomes   step 16 only: the three held-out outcomes and the pandemic-years checks at K=$(K) (5 to 10 minutes)"
	@echo "make mixture    step 17 only: factor mixture models on real and simulated data (1 to 2 hours; JOBS=$(JOBS) at a time)"
	@echo "make site-data  write the website's data files to site/static/data from the results (about a minute)"
	@echo "make figures    redraw the results figures from existing outputs"
	@echo "make compare    our code against StepMix (saved fits), scikit-learn and SciPy (refit; about 5 minutes)"
	@echo "make overview   the data-overview figures (needs data/interim from 'make download')"
	@echo "make paper      build paper/main.pdf and paper/supplement.pdf from the committed figures (needs LaTeX)"
	@echo "make class-paper  build paper/class/main.pdf, the course paper (needs LaTeX)"
	@echo "make download   steps 1 and 2 from the Census files (about 60 MB; not needed for anything else)"
	@echo "make all        fit + sweep"
	@echo "Steps 18 to 29 are run directly; the README lists them."
	@echo "Options: PY='$(PY)' BACKEND=$(BACKEND) STARTS=$(STARTS) NBOOT=$(NBOOT) KS='$(KS)' K=$(K) JOBS=$(JOBS)"

all: fit sweep

# data/processed/analysis.parquet and codebook.csv are committed, so nothing
# below needs the download. Rebuild them on purpose with `make download`.
download:
	$(PY) scripts/01_select.py --download
	$(PY) scripts/02_encode.py

fit:
	$(PY) scripts/03_fit_lca.py --backend $(BACKEND) --results $(FIT_RESULTS) --n-starts $(STARTS) --permutation-null

sweep:
	PY="$(PY)" BACKEND=$(BACKEND) STARTS=$(STARTS) NBOOT=$(NBOOT) bash scripts/sweep_k.sh $(KS)

choose:
	$(PY) scripts/13_heldout_selection.py --backend $(BACKEND) --results $(FIT_RESULTS) --reuse-heldout

calibrate:
	$(PY) scripts/14_shape_and_stability.py --backend $(BACKEND) --results $(FIT_RESULTS)
	$(PY) scripts/15_replication_calibration.py --backend $(BACKEND) --results $(FIT_RESULTS)_k$(K) --k $(K)

outcomes:
	$(PY) scripts/16_outcomes.py --backend $(BACKEND) --results $(FIT_RESULTS)_k$(K) --k $(K)

mixture:
	$(PY) scripts/17_factor_mixture.py --results $(FIT_RESULTS) --jobs $(JOBS)

site-data:
	$(PY) scripts/build_site_data.py --results $(FIT_RESULTS)
	$(PY) scripts/build_site_simulations.py

figures:
	$(PY) scripts/make_results_figures.py --results $(FIT_RESULTS)
	$(PY) scripts/make_paper_figures.py
	$(PY) scripts/make_paper_tables.py
	$(PY) scripts/make_planned_tables.py
	$(PY) scripts/make_main_displays.py
	$(PY) scripts/make_map_figure.py --results results_cal
	$(PY) scripts/make_rates_tables.py
	$(PY) scripts/make_reanalysis_tables.py

compare:
	$(PY) scripts/compare_backends.py
	$(PY) scripts/compare_clustering.py

overview:
	$(PY) scripts/make_data_overview.py

paper:
	cd paper && latexmk -pdf -interaction=nonstopmode -halt-on-error supplement.tex && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

class-paper:
	cd paper/class && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

verify:
	$(PY) verify/check.py

verify-full:
	$(PY) scripts/53_saved_models.py --part rerun --results results_check --jobs $(JOBS)

test:
	$(PY) -m pytest -q -m "not slow"

smoke:
	$(PY) -m pytest -q -m slow

lint:
	$(PY) -m ruff check . && $(PY) -m ruff format --check .

clean:
	rm -rf results/*.json results/*.csv results/*.npz results/*.npy results/*.log results/figures results_k*/ results_reference*/
