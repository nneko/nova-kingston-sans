# Nova Kingston Sans 2.1.0 sources

The base uses the existing style sources plus the scripts under the empty suffix in source/family.json. Each other suffix selects one companion output group. The master stores a single copy of each script per style. Latin samples in the companions come from the same core, never from a separate drawing.

## Source geometry and distribution checks

Edit each glyph in its style SVG. The advance is recorded in the corresponding TTX. The four proportional masters already include the 8% enlargement. Monospace uses 1,240 units per spacing glyph and zero for combining marks. Its I, i and l live in `source/Monospace/Latin.svg`. The release step copies each expanded OTF byte for byte.

Run `python3 -B tests/unit/test_optical_sources.py` to check the approved geometry before compiling. The optical benchmarks remain in `tests/optical`. External notices are under `resources/licences` and ship in the licences directory of each distribution.

## Reading the specimens

The [family guide](../docs/Specification.html#faces) shows B and K in all five styles. The [script index](../docs/Specification.html#repertoire) counts distinct mappings by Unicode script across the combined family. Repeated Latin characters, alternate forms and additional weights do not increase that total. A mapped character alone does not establish correct shaping for a language.

## Build locally

Use the project's Python environment with requirements.txt installed. Run from the repository root.

```sh
make
make family-check
```

The default build publishes 80 OTFs in `build/opentype/` and 80 WOFFs in `build/woff/`. Each format includes the expanded base and fifteen companions in all five styles. The core fonts under `build/core/` are private intermediates. Use `make family` for the desktop set alone. The additional script checks write reports under `build/expanded/` and flag unresolved geometry findings.

## Source structure

Each `source/<style>/` directory contains one SVG sheet and one TTX file per script, such as `Arabic.svg` and `Arabic.ttx`. The SVG group ID is the glyph name, including unencoded contextual forms. Edit the path in font coordinates. Group transforms position samples on the sheet. The TTX supplies glyph order, mapping, advances, substitution and positioning. Preserve glyph IDs across both files. Spacing for the original repertoire remains in source/<style>/spacing.fea. New script positioning lives in GPOS inside the script TTX. Where the base already maps a code point its mapping wins.

The base adds Arabic and Hebrew. Extended Indic groups Devanagari, Bengali, Gujarati, Gurmukhi and Odia. Extended South groups Tamil, Telugu, Kannada, Malayalam and Sinhala. Extended Southeast groups Thai, Lao, Khmer, Myanmar, Javanese, Balinese and Tai Tham. Extended Caucasus groups Armenian and Georgian. Extended Ethiopic carries Ethiopic. Each extension also contains shared basic punctuation and ASCII for proofing. Place the base first in a fallback list. Test shaping with an engine that supports OpenType substitutions, mark anchors and bidirectional layout.

## Coverage in this review

Each style maps 141,602 of the 172,808 assignments in the project’s Unicode 18 inventory. The seven additions contribute 895 distinct assignments. The 31,206 remaining assignments are outside this review. The inventory measures character mapping. Language-specific shaping, regional variants and vertical text need separate evaluation. In particular the new Suriyani Malayalam forms are standalone drawings and have no new contextual substitutions.

## Validation limits

The UTF-8 input is decoded before mapping. The inventory uses Unicode 18.0 and excludes control codes, private-use assignments and surrogates. The character data includes format characters and variation selectors. A nominal mapping does not guarantee support for a sequence. Input methods, emoji sequences, regional alternates and language-specific readability require separate checks.

The five masters have identical mapped repertoires per group. The proof checks verify coverage of sample strings and fixed advances in sampled Monospace runs. These checks do not certify script fidelity. Review every geometry indicator against the language skeleton, including joins at the writing line and stacked marks. Test cursive transitions and clusters at text sizes. Monospace Arabic applies variable horizontal fitting, which can change stem weights. The italic transformation is mechanical. Further optical work and native-language review are required. A two-unit grid was used to resolve the SemiBold ethiopic443 contour.

Keep the licences in resources/licences and the root licence with derived fonts. Unicode data terms are in UNICODE-LICENSE.txt.

## Geometry review

Run `make` for the full distribution, diagonal and banner checks and script weight regression tests. Run `make family-check` to compare every compiled script program with the SVG geometry and TTX advances, verify shaping and check the geometry inventory. A new warning site causes an independent failure. The original zero-warning check also remains active, so the current script proofs fail that final gate.

The script weight fixture records twice the absolute ink area divided by perimeter. It detects changes in stroke mass. It cannot certify that the optical weight of every glyph is right. Compare marks and joins in shaped words at a shared em size. Check the geometry of a reversal before editing it. A smooth S-shaped transition can change curvature sign without a dimple. Check pinches against the script's intended joins and counters before changing their openings.

## Reference checks

The shaping fixture covers 50 strings in five styles. The expected clusters and glyph identities come from the fonts listed in [the source inventory](SOURCES.md). The test uses local fixtures and requires no network access. The checks cover selected contextual substitutions and cluster ordering. They do not establish that every join or mark position is correct.

Use the Unicode 18 chapters on [Armenian and Georgian](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-7/), [Hebrew and Arabic](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-9/), [South Asian scripts](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-12/), [Sri Lanka](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-13/), [Southeast Asia](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-16/) and [African scripts](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-19/) when reviewing script behaviour. Inspect the actual outlines and shaping alongside those rules. A matching warning in the reference face alone is insufficient to clear a site.

## Release checks

Run `make -k release-check` to collect failures across the core, companion fonts and Unicode inventory. Run `make docs` separately. Each SVG and its layout TTX sit directly beside the other sheets under the style name. The script identifiers in `source/family.json` select the sheets for each output. New groups also need shaping samples for each style.

`make unicode-check` compares all five style repertoires and the union of companion maps against the project’s Unicode 18 data. The output folder `build/expanded` contains per-script counts in `Coverage.csv` and missing assignments in `Gaps.csv`. The inventory excludes controls, private-use characters and surrogate code points. A complete inventory also needs independent testing of sequences, mark positioning and contextual forms.

`JoinEvidence.csv` accompanies `review.csv` and records the angle between adjacent tangents when the join is unique. A continuous tangent can coexist with an abrupt curvature change. This diagnostic does not waive a geometry failure. A repeated glyph may have multiple reported sites.

## Additional companion outputs

The two Han outputs share one master inventory and contain 71,758 additional ideograph assignments, including compatibility forms. Their division keeps each individual font inside the OpenType glyph limit.

Extended American carries Canadian Aboriginal syllabics and Cherokee. Extended African carries Bamum, Vai and Adlam. Extended Asian carries Yi, Tangut, Tibetan and Mongolian. Extended Caucasus also contains Syriac. Extended Historic carries cuneiform and Egyptian hieroglyphs. Extended Symbols carries grid forms, Braille and phonetic letters. Extended Letters, Extended Signs and Extended Mathematics contain the remaining supplementary studies.

The editable sheet layout reserves a 200-unit minimum horizontal or vertical gap between ink bounds and a 100-unit margin. This affects sheet transforms only. Shaped text uses the font metrics. The cluster test detects new or enlarged intersections in the tested strings, including across spaces. Inherited contacts are recorded separately because some scripts have joined letters or continuous headlines. Existing contact is not automatic approval.
