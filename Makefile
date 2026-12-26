.DEFAULT_GOAL := master
.PHONY: master
master: release

.PHONY: version
version:
	@$(PYTHON) -B -c "import sys; sys.path.insert(0, 'aux'); from release import release_version; print(release_version())"
.PHONY: verify
verify: test-all test-csv

STYLES := Regular SemiBold Bold Italic Monospace
PYTHON ?= python3
# A single scheduler owns the process budget, including under make -j.
.NOTPARALLEL:
export JOBS PROFILE NKS_CACHE
export NKS_MEASUREMENTS := $(CURDIR)/build/cache/measurements
RUN = $(PYTHON) -B aux/nks_jobs.py
CHECK = $(RUN)
# Collect test results only for a single, complete release or diagnostic invocation.
REQUESTED := $(if $(MAKECMDGOALS),$(MAKECMDGOALS),master)
ifneq ($(filter master release diagnose,$(REQUESTED)),)
ifneq ($(words $(filter-out clean clean-all,$(REQUESTED))),1)
$(error Run master, release or diagnose as a separate make invocation)
endif
CHECK = $(PYTHON) -B aux/validation_run.py
endif
OTF := $(STYLES:%=build/core/opentype/NovaKingstonSans-%.otf)
CFF := $(STYLES:%=build/outlines/%.cff)
.PHONY: all outlines otf woff test banner FORCE
.PHONY: core test-distribution
all: woff

.PHONY: clean clean-all
clean:
	@if test -d ./build; then find ./build -mindepth 1 -maxdepth 1 ! -name logs -exec rm -rf {} +; fi

clean-all:
	rm -rf ./build

outlines:
	$(RUN) styles outlines $(STYLES)

core: outlines
	$(RUN) styles core $(STYLES)

otf: core resources/licences aux/notices.py
	$(RUN) run aux/build-family.py
	$(RUN) run aux/notices.py

woff: otf
	$(RUN) run aux/webfonts.py

# Always check signatures, even for edits with unchanged modification times.
FORCE:

$(CFF): build/outlines/%.cff: FORCE source/%/dictionary.json source/%/extra/notdef.svg source/%/metadata.ttx aux/%.index aux/compile-outlines.py
	$(RUN) run aux/incremental.py outlines $*

$(OTF): build/core/opentype/NovaKingstonSans-%.otf: build/outlines/%.cff source/%/spacing.fea source/%/metadata.ttx aux/build.py FORCE
	$(RUN) run aux/incremental.py core $*

banner: otf
	$(RUN) run aux/banner.py build/banner.svg

test: all check-python review test-distribution stage-specification
	$(CHECK) group tests/unit/test_jobs.py + tests/unit/test_validation_run.py
	$(CHECK) group tests/unit/test_incremental.py + tests/unit/test_release_metadata.py + tests/unit/test_manifest.py + tests/integration/test_tables.py + tests/integration/svg_outlines.py + tests/integration/identity.py + tests/integration/locked.py + tests/integration/regression.py + tests/integration/spacing.py + tests/integration/clearance.py + tests/integration/recompile.py + tests/integration/test_family.py + tests/integration/layout.py + tests/integration/specimen.py

.PHONY: test-all test-render test-geometry test-optical
export CXX
test-all: test test-render test-geometry test-optical

test-render: core check-python
	$(CHECK) group tests/integration/render.py

test-geometry: core check-python stage-specification
	$(CHECK) group tests/integration/capital_proportions.py + tests/integration/latin_attachments.py + tests/integration/latin_joins.py + tests/integration/diagonal_quality.py
	$(CHECK) run tests/integration/script_weights.py
	$(CHECK) run tests/integration/baseline.py
	$(CHECK) group tests/integration/terminals.py + tests/integration/roundness.py + tests/integration/latin_height.py + tests/integration/axis.py + tests/integration/joins.py + tests/integration/pinches.py + tests/integration/dimples.py + tests/unit/test_measurement.py + tests/integration/contours.py build/validation/previous + tests/integration/release_geometry.py build/validation/previous + tests/integration/release_shoulders.py build/validation/previous + tests/integration/adjacent.py build/validation/previous

test-optical: core check-python test-heights
	$(CHECK) run tests/optical/suite.py

.PHONY: check-python
check-python:
	$(PYTHON) -B -c "import sys; sys.exit(0 if __debug__ else 'Disable Python optimization to enable validation assertions')"

.PHONY: test-csv test-all-csv
test-csv: core check-python test-heights-csv
	$(CHECK) run tests/optical/offline.py

test-all-csv: test test-render test-geometry test-csv

.PHONY: review
review: test-csv
	$(CHECK) group tests/integration/sign_checks.py

.PHONY: docs specification samples update-samples stage-specification
samples: otf check-python
	$(RUN) run aux/readme_samples.py
	$(CHECK) group tests/unit/test_readme_templates.py + tests/unit/test_publish_docs.py + tests/integration/readme_samples.py

update-samples: samples
	$(RUN) run aux/publish_docs.py --samples

# Only explicit publication goals may write tracked documentation here.
# The specimen check needs the plain banner, but no gallery images.
specification: all check-python
	$(RUN) run aux/readme_samples.py --banner
	$(RUN) run aux/refresh-samples.py
	$(RUN) group tests/unit/test_publish_docs.py + tests/integration/specimen.py
	$(RUN) run aux/publish_docs.py --specification

stage-specification: all check-python samples
	$(RUN) run aux/refresh-samples.py

docs: stage-specification test-csv
	$(CHECK) run tests/integration/specimen.py
	$(RUN) run aux/docs.py

.PHONY: test-heights test-heights-csv
test-heights: core check-python
	$(CHECK) group tests/integration/height_benchmark.py

test-heights-csv: core check-python
	$(CHECK) group tests/integration/height_benchmark.py --csv

.PHONY: family family-check family-inventory
family: otf

family-inventory: family check-python
	$(CHECK) run aux/coverage.py

family-check: family-inventory
	$(CHECK) group tests/integration/geometry_controls.py + tests/integration/han_repertoire.py + tests/integration/mapped_ink.py
	$(CHECK) run tests/integration/sheet_spacing.py
	$(CHECK) group tests/integration/sheet_labels.py + tests/integration/symbol_construction.py + tests/integration/derived_capitals.py + tests/integration/runic_geometry.py + tests/integration/archaic_numbers.py + tests/integration/vector_masters.py + tests/integration/ogham_wedges.py
	$(CHECK) run tests/integration/derived_joins.py
	$(CHECK) run tests/integration/modifier_bases.py
	$(CHECK) group tests/integration/notation.py + tests/integration/slot_inventory.py
	$(CHECK) run tests/integration/script_sources.py
	$(CHECK) group tests/integration/script_shaping.py + tests/integration/script_spacing.py
	$(CHECK) run aux/check-family.py
	$(CHECK) run aux/check-script-geometry.py

.PHONY: unicode-check release-check
unicode-check: family-inventory
	$(PYTHON) -B -c "import csv; n=sum(1 for _ in csv.DictReader(open('build/expanded/Gaps.csv'))); print(n, 'unmapped Unicode assignments'); raise SystemExit(int(n>0))"

release-check: verify review family-check unicode-check test-version

.PHONY: test-version
test-distribution: test-version
	$(CHECK) group tests/unit/test_outline_compare.py + tests/integration/distribution.py + tests/integration/optical_outputs.py + tests/unit/test_optical_sources.py + tests/integration/optical_clearance.py

test-version: all check-python
	$(CHECK) group tests/integration/release_version.py + tests/unit/test_source_identity.py

.PHONY: release diagnose validation-start
validation-start: check-python
	$(PYTHON) -B aux/validation_run.py start

# Log the entire validation graph once. The child inherits JOBS and PROFILE.
ifeq ($(NKS_LOG_CHILD),1)
# .NOTPARALLEL keeps initialization before the first check and the gate last.
diagnose release: validation-start verify family-check
	$(PYTHON) -B aux/validation_run.py finish
	$(if $(filter release,$@),$(RUN) run aux/docs.py)
	$(if $(filter release,$@),$(RUN) run aux/release.py)
	$(if $(filter release,$@),$(RUN) run aux/publish_docs.py)
else
diagnose release:
	@/bin/bash aux/build-log.sh "$(MAKE)" "$@"
endif
