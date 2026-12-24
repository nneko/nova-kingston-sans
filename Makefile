.DEFAULT_GOAL := verify
.PHONY: verify
verify: test-all test-csv

STYLES := Regular SemiBold Bold Italic Monospace
PYTHON ?= python3
OTF := $(STYLES:%=build/core/opentype/NovaKingstonSans-%.otf)
CFF := $(STYLES:%=build/outlines/%.cff)
.PHONY: all outlines otf woff test banner FORCE
.PHONY: core test-distribution
all: woff

.PHONY: clean
clean:
	rm -rf ./build

outlines: $(CFF)

core: $(OTF)

otf: core
	$(PYTHON) -B aux/build-family.py
	$(PYTHON) -B aux/notices.py

woff: otf
	$(PYTHON) -B aux/webfonts.py

# Always check signatures, even for edits with unchanged modification times.
FORCE:

$(CFF): build/outlines/%.cff: FORCE source/%/dictionary.json source/%/extra/notdef.svg source/%/metadata.ttx aux/%.index aux/compile-outlines.py
	$(PYTHON) -B aux/incremental.py outlines $*

$(OTF): build/core/opentype/NovaKingstonSans-%.otf: build/outlines/%.cff source/%/spacing.fea source/%/metadata.ttx aux/build.py FORCE
	$(PYTHON) -B aux/incremental.py core $*

banner: core
	$(PYTHON) -B aux/banner.py build/banner.svg

test: all check-python review test-distribution
	$(PYTHON) -B tests/unit/test_incremental.py
	$(PYTHON) -B tests/unit/test_release_metadata.py
	$(PYTHON) -B tests/unit/test_manifest.py
	$(PYTHON) -B tests/integration/test_tables.py
	$(PYTHON) -B tests/integration/svg_outlines.py
	$(PYTHON) -B tests/integration/identity.py
	$(PYTHON) -B tests/integration/locked.py
	$(PYTHON) -B tests/integration/regression.py
	$(PYTHON) -B tests/integration/spacing.py
	$(PYTHON) -B tests/integration/clearance.py
	$(PYTHON) -B tests/integration/recompile.py
	$(PYTHON) -B tests/integration/test_family.py
	$(PYTHON) -B tests/integration/layout.py
	$(PYTHON) -B tests/integration/specimen.py

.PHONY: test-all test-render test-geometry test-optical
export CXX
test-all: test test-render test-geometry test-optical

test-render: core check-python
	$(PYTHON) -B tests/integration/render.py

test-geometry: core check-python
	$(PYTHON) -B tests/integration/capital_proportions.py
	$(PYTHON) -B tests/integration/latin_joins.py
	$(PYTHON) -B tests/integration/diagonal_quality.py
	$(PYTHON) -B tests/integration/script_weights.py
	$(PYTHON) -B tests/integration/baseline.py
	$(PYTHON) -B tests/integration/terminals.py
	$(PYTHON) -B tests/integration/roundness.py
	$(PYTHON) -B tests/integration/latin_height.py
	$(PYTHON) -B tests/integration/axis.py
	$(PYTHON) -B tests/integration/joins.py
	$(PYTHON) -B tests/integration/pinches.py
	$(PYTHON) -B tests/integration/dimples.py
	$(PYTHON) -B tests/unit/test_measurement.py
	$(PYTHON) -B tests/integration/contours.py build/validation/previous
	$(PYTHON) -B tests/integration/release_geometry.py build/validation/previous
	$(PYTHON) -B tests/integration/release_shoulders.py build/validation/previous
	$(PYTHON) -B tests/integration/adjacent.py build/validation/previous

test-optical: core check-python test-heights
	$(PYTHON) -B tests/optical/suite.py

.PHONY: check-python
check-python:
	$(PYTHON) -B -c "import sys; sys.exit(0 if __debug__ else 'Disable Python optimization to enable validation assertions')"

.PHONY: test-csv test-all-csv
test-csv: $(OTF) check-python test-heights-csv
	$(PYTHON) -B tests/optical/offline.py

test-all-csv: test test-render test-geometry test-csv

.PHONY: review
review: test-csv
	$(PYTHON) -B tests/integration/sign_checks.py

.PHONY: docs
docs: check-python
	$(PYTHON) -B aux/docs.py

.PHONY: test-heights test-heights-csv
test-heights: $(OTF) check-python
	$(PYTHON) -B tests/integration/height_benchmark.py

test-heights-csv: $(OTF) check-python
	$(PYTHON) -B tests/integration/height_benchmark.py --csv

.PHONY: family family-check family-inventory
family: otf

family-inventory: family check-python
	$(PYTHON) -B aux/coverage.py

family-check: family-inventory
	$(PYTHON) -B tests/integration/han_repertoire.py
	$(PYTHON) -B tests/integration/mapped_ink.py
	$(PYTHON) -B tests/integration/sheet_spacing.py
	$(PYTHON) -B tests/integration/sheet_labels.py
	$(PYTHON) -B tests/integration/symbol_construction.py
	$(PYTHON) -B tests/integration/derived_capitals.py
	$(PYTHON) -B tests/integration/runic_geometry.py
	$(PYTHON) -B tests/integration/archaic_numbers.py
	$(PYTHON) -B tests/integration/vector_masters.py
	$(PYTHON) -B tests/integration/ogham_wedges.py
	$(PYTHON) -B tests/integration/modifier_bases.py
	$(PYTHON) -B tests/integration/notation.py
	$(PYTHON) -B tests/integration/slot_inventory.py
	$(PYTHON) -B tests/integration/script_sources.py
	$(PYTHON) -B tests/integration/script_shaping.py
	$(PYTHON) -B tests/integration/script_spacing.py
	$(PYTHON) -B aux/check-family.py
	$(PYTHON) -B aux/check-script-geometry.py

.PHONY: unicode-check release-check
unicode-check: family-inventory
	$(PYTHON) -B -c "import csv; n=sum(1 for _ in csv.DictReader(open('build/expanded/Gaps.csv'))); print(n, 'unmapped Unicode assignments'); raise SystemExit(int(n>0))"

release-check: verify review family-check unicode-check test-version

.PHONY: test-version
test-distribution: test-version
	$(PYTHON) -B tests/integration/distribution.py

test-version: all check-python
	$(PYTHON) -B tests/integration/release_version.py

.PHONY: release
release: verify family-check
	$(PYTHON) -B aux/release.py
