# Building Nova Kingston Sans 2.1.0

Run `make version` to print the release version from the five style dictionaries without compiling fonts. The release tag is `v2.1.0`. The CFF version and OpenType name records carry `2.1.0`. The numeric `head.fontRevision` is `2.100`.

The Git tag is a publishing convention. `make test-version` compares the 170 core and distributed files with their SHA-256 records in `build/.state/`. Published OTFs have separate stamps that include the expanded OTF, optical SVG, metrics and publication code. The checks read version values from the five source dictionaries and metadata files. Changing the Git tag or renaming the ZIPs after packaging has no effect on validation. A missing stamp, a changed output or inconsistent font metadata fails the check.

[Project overview](../README.md) · [Design specification](Specification.html)

## Specification previews

The 18 px specification template in `docs/Specification.html.in` references the local release WOFF files. Run `make stage-specification` for a standalone preview at `build/docs/Specification.html`. Both `make release` and `make diagnose` regenerate and test it. The standalone page embeds five document-specific WOFF subsets from the current release. They include printable ASCII, the guide text, accessibility labels, regression probes and required layout glyphs. The specimen check verifies coverage, outlines, metrics and shaped text against the desktop fonts. The full distribution checks still compare the complete web and desktop fonts. To inspect the page before publishing, open `build/docs/Specification.html` after `make stage-specification`. Measurements and specimen outlines come from the desktop distribution.

## Source geometry and distribution checks

Edit each glyph in its style SVG. The advance is recorded in the corresponding TTX. The four proportional masters already include the 8% enlargement. Monospace uses 1,240 units per spacing glyph and zero for combining marks. Its I, i and l live in `source/Monospace/Latin.svg`. The release step copies each expanded OTF byte for byte.

Run `python3 -B tests/unit/test_optical_sources.py` to check the approved geometry before compiling. The optical benchmarks remain in `tests/optical`. External notices are under `resources/licences` and ship in the licences directory of each distribution.


## Build from the full ZIP

The archive includes the source and validation assets. Extract it, open the repository directory and use GNU Make, a C++17 compiler and Python with venv. On Apple Silicon with CPython 3.9, the included wheels support an offline installation.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --no-index --find-links=aux/wheels -r requirements.txt
make
make docs
```

For other platforms or Python versions, use `python3 -m pip install -r requirements.txt` in the virtual environment to fetch compatible packages. The build and tests then run offline.

## Prepare a checkout

On Linux or macOS, use Git, GNU Make and Python 3 with venv. The CI workflow uses Python 3.11. For the full suite, install a C++17 compiler. On Debian or Ubuntu the relevant packages are `git make python3-venv g++`. On macOS the Command Line Tools provide Make and Clang. Install Python separately if needed. Select a compiler with `make CXX=g++ test-all` or `make CXX=clang++ test-all`.

The pinned Python packages include HarfBuzz through uharfbuzz, FreeType through Pillow wheels, fontTools and skia-pathops. If building Pillow from source, enable FreeType support. Once the packages and repository files are available, all targets work offline. No system fonts, CoreText, RAQM or display server are required.

```sh
git clone https://github.com/nneko/nova-Kingston-sans.git
cd nova-Kingston-sans
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
```

An ordinary Git checkout includes every source and validation fixture. The GitHub source archive and a fresh clone use the same build commands.

Use a fresh checkout to verify a release. The build stages generated files under `build/` before publishing the validated documentation. It preserves the checked-in masters and validation fixtures. Override the interpreter with `make PYTHON=.venv/bin/python` if needed. Run Python with assertions enabled.

## Clean release and gallery

For a clean release with profiling and logging, run this command from the repository root.

```sh
make clean && make PROFILE=1
```

The release runs in parallel and streams standard output, errors and total timing to the terminal and to a new `build/logs/build-YYYYMMDD-HHMMSS-PID.log`. A failed build or a failed log write returns a nonzero exit status. Plain `make`, `make master`, `make release` and `make diagnose` log automatically. Profiling adds per-command timings in `build/profile/timings.jsonl`.

`make clean` keeps the console logs. It clears the profile, validation reports, caches and generated releases. Use `make clean-all` to remove all of `build/`, including the logs.

Open `build/README.md` to preview the gallery with the same image paths as the repository README. Its source and licence links resolve back to the checkout.

Plain `make`, `make master` and `make release` share the same workflow. After preparing the desktop and web distributions, the build renders the seven gallery SVGs in `build/docs/samples/`, the banner in `build/docs/banner.svg` and the standalone `build/docs/Specification.html`. The validation summary is in `build/validation/summary.json`. A passing run creates a timestamped documentation snapshot with the gallery and its artwork licence, then packages and verifies the two font archives. The artwork stays outside both font ZIPs. Use `make diagnose` to collect checks without publishing a snapshot or archives.

The templates in `docs/samples/templates/` store the original artwork, copy, colour and positioning. HarfBuzz shapes the labels from the current desktop distribution. Growing in Colour fits its headlines by uniform scaling. Kingston After Dark adjusts tracking to reach the same margins. The editor and terminal use 1,240-unit Mono cells. Tests check for missing glyphs, clipping, collisions between labels, alignment and changed artwork. Review layout changes before revising `tests/gallery-layout.json`.

After validation, snapshot creation and ZIP verification succeed, the release automatically publishes `docs/Specification.html`, its five subsets in `docs/fonts/`, `docs/banner.svg` and the seven gallery SVGs in `docs/samples/`. It skips byte-identical files. A failed check or missing output leaves tracked documentation intact. If a replacement fails, the publisher restores files already replaced.

The README links to `docs/Specification.html`. Commit that file and the five generated WOFFs in `docs/fonts/` together. They work offline on a fresh checkout and survive both cleanup commands. The template remains the source for prose, styles and specimen placeholders. The 18 px reading size applies only to the guide. The diagram generator measures the current desktop outlines in font units. Script studies use the Regular base and companion OTFs, shape the selected clusters and embed their paths. The coverage inventory in the template and the samples in `aux/script_plates.py` must stay in sync. The kerning pairs use a shared scale and origin.

Run `make stage-specification` to preview the linked page at `build/docs/repository/Specification.html` and the portable page at `build/docs/Specification.html`. Both contain all generated plates, spacing diagrams, metrics and reading samples. The specimen test reinserts the five local font files into the linked page and requires byte-for-byte equality with the portable page. The release snapshot uses the portable copy.

### Publish documentation independently

Run `make specification` after editing the specification template. It refreshes the desktop and web font prerequisites, stages the plain banner for comparison, generates both pages and runs the publication and specimen checks in parallel. Only the linked HTML and its five local font subsets are published. The portable HTML remains in `build/docs/`.

Run `make update-samples` after editing gallery templates. It refreshes the desktop font prerequisites, renders the banner and seven samples, then runs the template, publication and rendered artwork checks before publishing the eight SVGs. The specification and its fonts stay untouched.

Both commands reuse existing font outputs when current. Neither creates archives, consumes an earlier validation report or certifies a release. A failed check prevents publication. A failed replacement restores earlier files. Use `make samples` or `make stage-specification` to preview changes without publishing.

The default release stages both sets, runs all 71 checks, creates the snapshot and verifies the release archives before publishing both sets together. `make diagnose` runs the checks without publishing.

Edit the page in `docs/Specification.html.in` and the artwork in `docs/samples/templates/`. Direct edits to generated outputs will be replaced on the next successful release. The publisher leaves the README text, templates and licences untouched. `make diagnose` only stages results.

## Choose a target

| Target | What it does |
| --- | --- |
| `make outlines` | Scan 495 SVG sheets and write one CFF per style to `build/outlines/`. |
| `make otf` | Build all 80 desktop fonts in `build/opentype/` with their licence notices. |
| `make woff` | Build all 80 OTFs and package their 80 WOFF counterparts in `build/woff/`. |
| `make` or `make master` | Build both formats, regenerate the gallery and specification, run the release checks, snapshot the docs and package both ZIPs. |
| `make samples` | Render and check the banner and all seven gallery images under `build/docs/`. |
| `make update-samples` | Validate and publish only the README banner and seven gallery SVGs. |
| `make specification` | Validate and publish only `docs/Specification.html` and its five WOFF subsets in `docs/fonts/`. |
| `make stage-specification` | Preview both specification formats and stage the gallery under `build/` without publishing. |
| `make all` | Build 80 OTFs and 80 WOFFs without running the test suite. |
| `make family` | Build the same expanded OTF set as `make otf`. |
| `make test-version` | Verify SHA-256 checksums and source metadata for all core and distributed files. |
| `make test-distribution` | Verify the file inventory, versions, Unicode mappings, licence notices and OTF/WOFF table equivalence. |
| `make release` | Run the default suite and extended family checks, then package verified OTF and WOFF ZIPs in `build/dist/`. |
| `make clean` | Clear generated outputs and retain `build/logs/`. |
| `make clean-all` | Delete the entire `build/` directory, including console logs. |
| `make test` | Run the complete build and the standard regression checks. |
| `make test-render` | Render every mapped character except NUL at 16, 32 and 64 pixels and shape multilingual samples. |
| `make test-geometry` | Compare contours, baselines, weight, shoulders and adjacent glyphs with the previous release. |
| `make test-optical` | Measure the bundled references and run the independent comparisons. |
| `make test-all` | Run all four validation targets using the bundled fonts. |
| `make test-csv` | Run optical validation with saved measurements only. |
| `make test-all-csv` | Run the full suite without the reference font downloads. |
| `make docs` | Generate a new documentation snapshot under `build/docs/` without replacing existing files. |
| `make banner` | Render the plain README banner. The specification banner from `make docs` adds cap height, x-height, baseline and descender guides to Kingston. |

Each target builds its prerequisites. For a complete build and validation, run `make`. The first build takes longer because every OTF must be compressed. Later runs scan all sheets and preserve identical CFF outputs. Use `make -j 2 all` to process two styles concurrently if memory permits. Publish only the two format directories.

## Package the family

Run `make` from the repository root. For each style, the empty group in `source/family.json` selects the expanded base, including Arabic and Hebrew. The other fifteen groups select companion fonts. The five styles together yield 80 files per format.

- `build/opentype/` contains the desktop distribution.
- `build/woff/` contains the web distribution with matching filenames apart from the extension.

Keep the README, licences and attribution files with each distribution. The core fonts under `build/core/` share names with the expanded base but contain only the original 46,491 mappings. Leave those files and the staging copies in `build/expanded/` out of release archives.

The default distribution check verifies each OTF against its input and output digests and each WOFF with its OTF, allowing the container checksum adjustment. For each style it combines the mappings from all sixteen groups and counts shared characters once. It compares the assigned code points with the 141,602 approved for 2.1.0 in [the repertoire inventory](../tests/fixtures/repertoire-2.0.0.txt). Each line gives an inclusive hexadecimal range. The test checks the inventory checksum and reports missing and unexpected characters separately. A character added in place of another fails even when the total stays unchanged.

## Create release archives

Run `make release` from the repository root after setup. It reuses unchanged fonts and runs both the default suite and `make family-check` before packaging. The extended checks cover script shaping, spacing, geometry and character construction. A failure stops packaging. Existing ZIPs from earlier runs may still be present.

For version 2.1.0 the two release assets are

- `build/dist/Nova-Kingston-Sans-2.1.0-OTF.zip` for desktop installation
- `build/dist/Nova-Kingston-Sans-2.1.0-WOFF.zip` for web use

Each ZIP extracts into its own versioned folder with 80 fonts, the format-specific `README.txt`, `LICENSE`, `UNICODE-LICENSE.txt`, `SOURCES.md` and the third-party `licences/` tree. The packager reads the version from the style dictionaries and checks both archives for the expected files and ZIP integrity before moving them into place.

A successful rerun replaces the two ZIPs for that version. If tests fail, older archives may still be present. Check the command result before uploading. `make clean` clears `build/dist/` and preserves `build/logs/`.

Packaging is local. The 2.1.0 release requires the approved repertoire. Use `make unicode-check` separately to check for gaps across the entire Unicode inventory.

## Incremental builds

Run `make` after changing a source. The first run with this version of the build tools establishes fingerprints in `build/.state/`. This can take as long as a full build. No cleanup is needed when applying an update.

Each stage checks the contents of its inputs and output. Editing a file without changing its timestamp still invalidates the affected stage. Touching an unchanged file does not. A missing or damaged output is regenerated or copied from its verified staging file. A failed stage records no new success.

- A change to a script SVG or layout TTX affects its group in that style. Editing Regular Tamil, for example, updates Extended South Regular.
- An outline, spacing or metadata change in a core style can affect the expanded base. Companion groups also update when their shared subset changes. Changes to the compiler or toolchain can invalidate multiple stages.
- A WOFF depends on the contents of its matching OTF. Changing documentation does not invalidate font outputs.
- `make core` followed by `make` reuses the verified core files. The default regression suite still runs on a cache hit, including checks that recompile tables in memory. The separate `make family-check` and `make release-check` gates also run their checks whenever requested.

Use `make all` to update only the distribution. Keep the cache with the build directory. The cache is local and should be excluded from release archives.

## Diagnosing a release

Run `make diagnose PROFILE=1` to update local outputs incrementally and run the same checks as `make release` without creating release archives. Run `make release PROFILE=1` when you also want the archives after a successful check. Either command runs the full release suite once. The separate `release-check` target retains its additional full Unicode coverage requirement.

The scheduler reports each check as passed, failed or blocked. Independent checks continue after failures. If historical baseline preparation fails, comparisons against those files are blocked. Compilation, setup and scheduler errors stop the command immediately. A nonzero check result or a blocked check prevents packaging. Existing archives from earlier runs may still be present.

See `build/validation/summary.json` for the current run status, commands, exit codes, timings, log paths and blocked prerequisites. A status of `running` following an interruption indicates an incomplete run. Logs are grouped by invocation under `build/validation/checks-*/`. Save any needed reports before `make clean`. Individual test targets retain their usual failure handling.

## Build performance

The default build and release targets choose a worker limit automatically. Start with the default. On a shared machine or when memory pressure is high, lower the limit. Use a positive integer for `JOBS`. Make runs the stages in dependency order and the Python scheduler runs independent work within each stage. Use `JOBS` to adjust parallelism. Make’s `-j` option does not increase this limit.

| Command | Purpose |
| --- | --- |
| `make release` | Build incrementally, run the default and extended family suites, then package and verify both archives. |
| `make release JOBS=4` | Allow up to four concurrent work items. |
| `make release JOBS=1` | Run the build and validation stages serially for diagnosis. |
| `make release PROFILE=1` | Include elapsed times for scheduled commands. |
| `make release JOBS=1 NKS_CACHE=0` | Bypass the validation caches while retaining the incremental font checks. |

The automatic limit reserves one logical processor when possible, allows one worker per 2 GiB of physical memory and caps the pool at eight. It always permits at least one worker. If memory information is unavailable, the estimate assumes 8 GiB. An explicit limit overrides the estimate. The largest sheets and font groups run early to reduce idle time at the end of a stage. Avoid simultaneous Make invocations in the same checkout because they share output paths.

### What runs in parallel

- Core outlines and OTF assembly run by style. The expanded families share the existing subset signatures. Each expanded OTF and WOFF has its own output and incremental checks.
- Independent tests run in separate processes. The historical baseline is prepared before tests that consume it. A test that distributes work across styles or sheets runs in a separate stage with the same worker limit.
- Source comparisons, stroke measurements, sheet spacing, modifier checks and optical cohorts use separate work items. The two optical reference modes retain their original comparisons and thresholds.
- Each geometry worker scans a face and independently rechecks its flagged outlines. The reporting step combines the per-face results in stable order, verifies the raw and classified inventories and retains the CSV reports.
- Both release archives are prepared in a temporary directory after validation. Publication starts only once both archives pass verification. A failed worker causes the stage to fail.

### Validation caches

The cache under `build/cache/` stores SVG pen commands in `geometry/`, TTX character mappings and advance widths in `mappings/`, and raw optical measurement streams in `measurements/`. Each entry is bound to its inputs with SHA-256 and checked for damage on read. Cache files are replaced atomically. A missing, damaged or outdated entry is recomputed. The drawing and layout sources remain authoritative.

The vector and mapping caches account for source content, the parser implementation and relevant tool versions. Optical entries depend on the engine binary, measurement code, font data, glyph selection, Python and HarfBuzz. Changes in compiler output can cause a fresh measurement. All comparisons, coverage checks, thresholds and release decisions are evaluated on every invocation of their targets. `NKS_CACHE=0` bypasses these caches for one invocation. Existing output signatures under `build/.state/` still apply. `make clean` removes both caches, the reports and all generated outputs.

### Timing a release

Run `make release PROFILE=1` for total elapsed time and per-command profiling. The scheduler appends one JSON record per scheduled command to `build/profile/timings.jsonl`, including the arguments, elapsed seconds, exit status, worker limit, scheduler process ID and completion time. Durations for concurrent tasks overlap. Adding them together overstates the total. Each command includes the time spent in its own child workers.

Compare serial and automatic runs on the same machine, source revision and toolchain. Compare two cold runs with the same clean starting state or two warm runs with unchanged inputs. Save any per-command profiles you need before running `make clean`. The first invocation after changing build scripts may invalidate earlier output signatures.

## Clean the build directory

Run `make clean` to keep only `build/logs/`. Run `make clean-all` to remove the logs as well. The command succeeds even if `build/` is already absent.

## Edit an outline

1. Locate the style and Unicode group in `source/<style>/*.svg`. For instance, `glyph-004B` identifies K. Edit its child path's `d` in font coordinates. Preserve the group ID, advance, sheet and presentation transform. Each inked glyph must contain one closed path, which can have several contours. Flatten any path transforms. The sheet's labels and positioning are for viewing.
2. Run `make outlines`. The compiler reads all 99 core sheets per style and the unencoded missing glyph in `extra/notdef.svg`. It writes CFF files only to `build/outlines/`.
3. Run `make otf` and inspect the result. The existing horizontal metrics come from `metadata.ttx`. Changes to advances, side bearings, font bounds, naming or positioning need corresponding source edits. Keep the fullwidth equivalents centred within their own advances.
4. Run `make test`. An unapproved edit should cause a fixture mismatch. Review the affected glyphs and compare the builds before accepting any change to expected values.

### How the conversion works

SVG paths supply every coordinate. The index in `aux/<style>.index` checks sheet membership and whether a glyph is blank. The compiler rounds absolute coordinates to the 16.16 grid before it encodes relative Type 2 operands. The SVG data-optimize flag controls compact encoding. Regular uses `grouping.json` to preserve operator grouping for 38 shapes. It contains operator names and operand counts only. A topology change that no longer fits the grouping uses the general encoder.

The CFF naming and matrix data live in `dictionary.json`. For one style run `python3 -B aux/compile-outlines.py Regular`. Build inputs exclude old release fonts. The manual review and geometry tests restore one frozen comparison release from numbered zlib chunks in `tests/fixtures/previous/` to `build/validation/previous/` and verify its SHA-256. Run `python3 -B tests/integration/baseline.py` before invoking a historical test directly. The earlier approved outline comparison uses per-glyph SHA-256 values in `tests/fixtures/<style>.sha256`. These cannot supply any drawing coordinates.

## Validation

The default suite checks the accepted inventory, all five character maps, changed programs against [the edit list](../tests/fixtures/svg-edits.json), SVG geometry, 260 fullwidth letter pairs, binary fingerprints, layout clearance, fontTools recompilation and decompressed WOFF equivalence. The CFF, Type 2 and OTF fingerprints are stored in `tests/fixtures/outlines.json`, `tests/fixtures/charstrings.json` and `tests/integration/family.json`. Keep those expectations independent of the build. Changing a hash without checking the diff can hide a regression.

The standard suite also checks embedded specimens and compares HarfBuzz glyph positions and advances to the GPOS rules. The build explicitly selects the fontTools layout packer so installing uharfbuzz preserves the approved OTF hashes. Run `make test-all` with Python assertions enabled and the validation inputs under `resources/` and `tests/fixtures/` present.

The geometry target first checks the measurement engine against a square, a counter, quadratic and cubic arches and an empty glyph. The full suite uses HarfBuzz to read unhinted curves and a shared C++17 program to integrate area, calculate curve extrema and measure strokes along 32 scanlines on each axis. The local binary stream uses native doubles and is discarded after each run. Pillow rasterizes the fonts through FreeType. Shaping and raster tests run separately on every host. The checks do not certify any specific operating system text renderer.

### Verify reference measurements

Use `make test-all` for release validation. It verifies the resource digests in `resources/SHA256SUMS`, measures the 14 reference faces used in the comparison and requires exact equality with the saved CSVs at their recorded precision. A missing font or a different value fails the check. The first mismatched line is reported. Checks never update their own expectations.

Use `make test-all-csv` without the reference fonts. It verifies the same 14 CSVs against `tests/fixtures/widths/checksums.json` and measures the five freshly built Nova styles. The source masters, previous Nova fixtures and Python dependencies are still required. The distribution notices have fallback copies in `aux/notices/`. Run `make test-optical` or `make test-csv` to isolate the comparison.

Both modes use identical scoring rules and check every style and script summary against `tests/fixtures/optical.json` from the earlier bundled-font benchmark. Reports go under `build/optical-*/validation/`. See `balance/` for per-glyph scores, `independent/` for the second scoring method, `review-24.csv` for the review sample and `uncovered.csv` for every visible character without a comparison across all styles. The prior Nova.csv is retained as historical data. It is not a reference font.

For an intentional reference upgrade, generate candidate CSVs in a new directory with `python3 -B tests/optical/references.py build/candidate-widths`. Review the differences and update the digests and expected summaries only after approval. The [CI workflow](../.github/workflows/validate.yml) runs both modes on Linux x86_64, Linux arm64 and macOS.

The fullwidth contour check compares vertical bounds and topology with the current Latin counterpart. Other glyphs use the previous build as their reference. Width comparisons use the reference assets in `resources/` and the batch column in `tests/manifest.csv`.

## Generate the documentation

Run `make docs` from the repository root. The command prints the new snapshot directory under `build/docs/` when validation succeeds. Each directory has a UTC timestamp and a unique suffix. Repeated runs preserve previous snapshots and the checked-in template.

Open `Specification.html` in that directory to read the validated specification offline. Each snapshot preserves the same font subsets embedded in the portable page.

The snapshot also contains `banner.svg`, `spacing.svg` and `LICENSE`. The manual comparisons and historical benchmark CSVs remain in the separate `build/optical-*/` validation directories.

This target refreshes the distribution before rendering. It runs the specimen and CSV checks. The historical comparison reports use the construction masters separately and are never embedded in the specification.

### Visual comparisons

Run `make review` to regenerate the inspection sheets using the checked-in reference measurements and current OTFs. Plain `make` and `make test` include this step. The command prints a fresh `build/optical-*/manual/` path. Open the files locally. The Noto comparison column appears when the reference font is present.

* `signs.svg` compares the earlier and revised number signs, both pinned numerals, the retained dollar sign, lowercase s and n.
* `greek.svg` shows standalone U+0344 and shaped iota and upsilon. The test checks equivalent input sequences, advance preservation, anchor positions and clearance. Compare the revised Greek positioning in `greek-placement.svg`. Use U+0308 followed by U+0301 when entering the decomposed marks.
* `lowercase.csv` records lower quartile stroke widths on both axes and twice area divided by perimeter for a–z, 4 and 7. The independent s check measures the spine normal to its tangent after removing italic slant.
* `s-variants.svg` and `s-variants.csv` compare the base letter with ten accented forms and the fullwidth letter. The check samples 94 horizontal levels between y=60 and y=990. The integrated cedilla has its own existing contour. Small edge differences are expected there.
* `nova-only.svg` shows characters without external coverage. Check internal stroke balance, terminals, proportions and counters.
* `keyboard.svg` covers all 95 US ANSI characters. `comparison.svg` and `five-styles.svg` record the reference selection changes.
* `review.html` supports exporting human decisions. Both 4 and 7 are pinned in the 24-character sample. All six uncovered symbols remain visible independently of the sample.

The external optical comparison measures relative weight, density and stroke widths. It cannot establish semantic correctness or require identical outlines.

### Latin body heights

Run `make test-geometry` or the default `make`. The same guides apply to all five styles, including the two heavier weights. Latin letters sit at 0 and reach 1,020 for lowercase bodies or 1,460 for capitals. The test measures outline extrema in font units with a tolerance of 0.01. Detached accents, dots, ascenders and descenders can extend beyond the body. Connected marks can obscure an extremum, so the direct check measures only the accessible edge in those cases. The contour test also checks vertical extents against the previous release, applying the new targets to the Latin bodies and preserving other scripts’ existing limits.

After `make otf`, run `python3 -B tests/integration/latin_height.py` to isolate the guide checks. All sheets also participate in the contour and weight checks. The non-Latin glyphs keep their script-specific vertical metrics.

### Reference height benchmark

Run `make test-heights` to check the five Nova OTFs against the body guides and compare all 28 bundled reference fonts with `tests/fixtures/reference-heights.csv`. Run `make test-heights-csv` without the resource fonts. This still measures the five compiled Nova fonts and checks the frozen reference checksum. The default build runs both modes through the optical and CSV tests. Reports are written to fresh `build/height-benchmark-*.csv` files.

The benchmark checks the 13 lowercase letters `acemnorsuvwxz` and all 26 capitals. It measures unhinted outline extrema in each font’s own units and reports normalized values per 1,000 em. Nova’s targets are 0 and 1,020 for lowercase bodies and 0 and 1,460 for capitals, with a tolerance below 0.01 font units. Reference letters retain their own measured limits. Review reference changes independently before changing the frozen data and its SHA-256 digest. The separate Latin height test covers accents, extensions and fullwidth forms.

The documentation build draws the multilingual header, letter construction diagrams and measured slash angles from the compiled family with `aux/construction.py`.

### Heavy-weight roundness and joins

Run `python3 -B tests/integration/roundness.py` after `make otf`. The default geometry suite includes this check. It measures the compiled SemiBold and Bold o on both contours. Each circle consists of sixteen cubic arcs. Sampled radial error must stay below 0.001 font units. The counter and the outside share the same centre at half the advance width and y = 510. The outer diameter is 1,020. The inner diameter is 584 in SemiBold and 532 in Bold.

The test also checks the two parallel edges of the z diagonal, the turns where g and h meet their stems, and base-outline identity in fullwidth and detached-accent forms. Letters with an integrated horn or ogonek have different contour structures and retain their own construction.

## Contour and terminal review

Run `make test-geometry` to check all five styles. The tests inspect individual stem feet, double low points, the M centre, diagonal edges and numeral counters. They check U and V row alignment and keep the intended top offsets of p, q, g and r. The heavy Q tail follows the Regular direction. Standard and fullwidth forms are checked together.

The all-script scan writes `build/validation/joins.csv` and compares it with the checked-in inventory. Each row identifies a change of curvature sign, a large curvature jump or a shallow turn at a join. These are review indicators. For example, a rounded terminal can reverse curvature while retaining a continuous tangent. Inspect new and removed rows alongside the SVGs before updating expectations. Run `python3 -B tests/integration/joins.py build/opentype build/candidate.csv` to produce an independent candidate report.

The comparison release and its integrity hashes are test data. Keep the numbered chunks together. For a distribution build alone, `make all` needs neither the historical comparison nor reference fonts.

The terminal test deliberately introduces defects in memory and verifies that each is rejected. It checks equivalent stroke width using twice the filled area divided by the contour perimeter. For the 2, the comparison is the mean of the 6 and 9 from the same style and width class. The accepted ratio is 0.98 to 1.04 for SemiBold and Bold and 0.94 to 1.04 for the other styles. These are internal balance checks. Reference-font deviations are reported separately.

## Unicode 18 validation

Use `make release-check` for the default suite, extended family checks and the stricter zero-gap Unicode check without packaging. Use `make -k release-check` to collect independent failures. The zero-gap check will fail while assignments outside the 2.1.0 repertoire remain unmapped.

The expanded reports are written under `build/expanded/`.

- `Coverage.csv` counts assigned characters once across outputs for a style. All styles must map the same repertoire. `Gaps.csv` lists every missing assignment.
- `Validation.json` separates Unicode coverage, source glyph programs, compiled slots including shared copies, and geometry sites. The geometry section counts only the additional sheets scanned by the expanded audit. Core geometry has separate checks under `build/validation/`.
- `review.csv` and `JoinEvidence.csv` identify geometry sites. An unclassified site has no verdict. A null confirmed-defect count means the inventory records acceptance without claiming an independent defect count.
- `StrokeReview.csv` reports estimated ink thickness by style and script. The estimate is twice the filled area divided by the perimeter. It depends on shape complexity. Compare flat strokes directly and review ligatures separately before approving weights. A stable measurement alone does not establish that a design is correct.

The Unicode 18.0 inventory uses [UnicodeData.txt](https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt) and [Scripts.txt](https://www.unicode.org/Public/18.0.0/ucd/Scripts.txt). Controls, surrogates and private use are outside the 172,808-character target. Codes with special rendering behavior need separate tests for shaping, positioning or variation sequences. Never fill a gap with a duplicate placeholder.

Each supplementary SVG group starts with its outline. A text label below it lists every direct Unicode mapping in the sheet's TTX. Contextual glyphs have an unencoded label and a source ID. These labels are proof annotations. They are excluded from CFF compilation.

The slot audit checks all five styles, including Monospace. It records every expanded output in `build/expanded/SlotInventory.csv`. Compare the number of compiled slots with the corresponding core inventory and the added source IDs. Shared core copies in companion faces count toward file size but contribute no new Unicode assignments.

## Geometry review by script

After the extended scan, run `python3 -B aux/validation_report.py`. In `build/expanded/GeometryByScript.csv`, each row counts the glyph programs scanned for one face and source sheet, the programs flagged at least once and the individual observations by category. A glyph may have several observations. Review the sites in `JoinEvidence.csv` before deciding whether a feature is intentional.


### Reading the geometry results

The 2.1.0 release retains the 2.0.0 Unicode repertoire. The extended geometry scan compares raw observations against the archived inventory for all 80 faces, including contour and edge identifiers. A second check compares the classified rows with the accepted baseline. Added, missing, duplicated, moved or reclassified observations fail validation.

The original scan recorded 1,071,295 observations. Six terminals and 36,325 smooth transitions have geometric evidence. The remaining 1,034,964 observations were accepted as the existing design baseline. Acceptance records a release decision and does not establish that every contour is defect-free. The historical filename `unresolved.csv` contains these rows for comparison. `Validation.json` reports them separately from new findings.

Core Latin attachments and counters have independent checks. The extended baseline cannot approve changes to those forms.

The revised modifier and compatibility outlines change the 2.0.1 source inventory to 1,071,258 observations, including 1,034,934 accepted observations. The release check compares the generated outlines against that inventory.

### Modifier and derivative outlines

Run `python3 -B tests/integration/derived_joins.py` directly from the project root to check the SVG and TTX sources without building fonts. This check also runs during `make family-check` and `make release`.

The check covers mapped outlines with Unicode decompositions, modifier letters and symbols, and character names containing “MODIFIER” or “ WITH ”. It compares all five styles with their own contour and counter measurements, including changes after merging overlaps, shallow tangent breaks and short ledges. It also verifies the scale, advance and position of each Modifiers sheet outline against its base letter and checks the terminal joins of the Chinese tone marks. Existing differences between scripts and weights are recorded separately. An unchanged measurement alone does not establish that an outline is correct.

The stroke test reads the SVG outlines directly and checks the Chinese tone terminals for smooth closure before comparing their weights with the reference measurements. Keep the SVGs and `tests/fixtures/script-weight.json` from the same source revision. Cleaning generated fonts cannot repair mismatched sources.

The derivative check also verifies the enclosed areas at mathematical intersections and CJK compatibility joins, including the retained counter in mathematical bold script E.
