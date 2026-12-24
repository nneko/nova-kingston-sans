![Nova Kingston Sans with extended Latin, Greek, Cyrillic, Arabic, Hebrew, Tamil, Thai, Japanese, Han and Korean samples](docs/banner.svg)

# Nova Kingston Sans 2.0.0

Version 2.0.0 expands the multilingual family and refines the letterforms across all five styles. The [source credits](source/SOURCES.md) identify the Noto contributions to the expanded family. Keep the [licence notices](source/licences) with the sources.

[Build instructions](docs/Build.md) · [Design specification](docs/Specification.html) · [Validation manifest](tests/manifest.csv) · [Licence](LICENSE)

**Nova Kingston Sans gives everyday lettering a new voice.**

Designed for n-os, Nova Kingston Sans takes its distinctive lowercase **n** from the n-os wordmark. The long, level shoulder turns into the right stem in a short curve.

*Nova* means new. In Kingston, Jamaica’s capital, you can hear that idea of renewal in the music. A familiar rhythm takes on a different character each time a new voice rides it.

Look at **Kingston**. The two **n**’s carry the beat. Between them, the **g** swings below the baseline and the **s** curls back on itself. Broad capitals give a dance poster presence across the street. At reading size, rounded terminals and open counters bring warmth and clarity to a line of text.

## Four influences in the lettering

[**Chiron GoRound TC**](resources/chiron/) supplied the starting outlines. Its rounded stroke endings informed the soft caps of the **H** and the way curves flow into straight strokes. That shared construction connects the Latin and East Asian forms.

[**Proxima Nova**](https://www.marksimonson.com/fonts/view/proxima-nova/) inspired the balance between simple geometry and comfortable reading proportions. Compare the round **o** with the narrower **n** and the open mouth of the **e**.

[**Gotham**](https://www.typography.com/fonts/gotham) inspired the directness of the capitals. The wide stance of the **H** and the clear horizontal arms of the **E** give short labels the confidence of street lettering.

The distinctive arches of the [**Panama Country Brand**](https://panama.pa/en/brand-toolkit/) inspired the crossbar of the capital **A**. It rises gently between the two legs and curves into each, a nod to Panama’s role in bringing the world together by connecting the Atlantic and Pacific oceans.

## Family and coverage

Regular, SemiBold, Bold, Italic and Monospace share a common design. In **BANK**, the nearly level waist of B leads into the arch of A. The diagonal of N sweeps down to the right and the upper arm of K answers it in the opposite direction.

The expanded source review maps 141,602 distinct Unicode code points across the base and fifteen companion groups per style. Shared characters count once. The [style guide](docs/Specification.html#repertoire) describes script conventions and partial coverage. The [source notes](source/README.md) explain how the groups fit together.

## Use the fonts

For published versions, download the [release files](https://github.com/nneko/nova-Kingston-sans/releases). Install the OpenType files for desktop use or serve the WOFF files on the web. Keep the accompanying LICENSE with the fonts.

## Build from source

Linux and macOS share one build and validation suite. The full suite uses a C++17 compiler, HarfBuzz and FreeType. Follow the [build and validation guide](docs/Build.md) to prepare Python and reproduce the release. Run the following commands from the repository root after setup.

```sh
make
```

Each format contains five base fonts and 75 companions. Distribute `build/opentype/` and `build/woff/` with their notices. The five core fonts in `build/core/` are intermediate files for compilation and testing.

| Command | Result |
| --- | --- |
| `make outlines` | Compile all SVG outlines into five generated CFF files in `build/outlines/` |
| `make otf` | Build all 80 desktop fonts in `build/opentype/` with their licence notices. |
| `make woff` | Build all 80 OTFs and package their 80 WOFF counterparts in `build/woff/`. |
| `make` | Build both distribution directories and run the core, distribution and optical checks. |
| `make all` | Build 80 OTFs and 80 WOFFs without running the test suite. |
| `make test-version` | Check the 2.0.0 metadata in both formats for the core and expanded family. |
| `make test-distribution` | Verify the file inventory, versions, Unicode mappings, licence notices and OTF/WOFF table equivalence. |
| `make clean` | Delete the entire `build/` directory, including generated fonts, validation reports and documentation snapshots. |
| `make review` | Generate manual inspection SVGs and the interactive checklist from local CSV references |
| `make test` | Build both formats and run the regression suite |
| `make test-all` | Include rendering, geometry and optical comparisons against bundled fonts |
| `make test-all-csv` | Run the same suite using verified CSVs without reference downloads |
| `make test-heights` | Check the Latin guides and measure the bundled reference fonts |
| `make test-heights-csv` | Check the same guides using the saved reference measurements |
| `make docs` | Generate a new documentation snapshot under `build/docs/` without replacing existing files. |
| `make family` | Build the same expanded OTF set as `make otf`. |
| `make family-check` | Check shaped text, coverage and open geometry findings. The script proofs remain under review. |
| `make -k release-check` | Run the core and expanded tests and enforce full Unicode coverage. The review sources currently fail this gate. |
| `make banner` | Draw the README specimen from compiled glyphs in `build/banner.svg` |

## Project files

The [SVG sheets](source/) provide the outlines. Each style has XML metadata in `metadata.ttx` and OpenType positioning rules in `spacing.fea`. Every glyph is compiled from SVG. Generated CFF files live in `build/outlines/`. Historical comparison data is used only for validation and review. The [manifest](tests/manifest.csv) records the accepted mappings and their 99 validation batches.

## Licensing and attribution

The [root LICENSE](LICENSE) contains two separate grants. SIL OFL 1.1 covers the Chiron-derived font software, including modified outlines, source fonts and distributed fonts. BSD 3-Clause applies to independently authored project tooling. Both font formats ship with the root LICENSE.

Reference families retain their own terms. See the [reference inventory](resources/Sources.csv) and the LICENSE in each family directory.
