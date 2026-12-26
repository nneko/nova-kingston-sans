![Nova Kingston Sans with extended Latin, Greek, Cyrillic, Arabic, Hebrew, Tamil, Thai, Japanese, Han and Korean samples](docs/banner.svg)

# Nova Kingston Sans 2.1.0

**Nova Kingston Sans gives everyday lettering a new voice.**

Across a line of text, straight strokes alternate with gentle arches and sweeping diagonals. That rhythm, together with circular forms and softly rounded terminals, gives Nova Kingston Sans its distinctive character.

Designed as a system typeface, the family pairs open counters with even spacing to keep menus, notifications and longer passages easy to read. At larger sizes, its broad capitals and expressive curves give concert posters, album covers and editorial headlines a bold presence.

Nova Kingston Sans grew out of the n-os project, drawing its earliest inspiration from the project’s wordmark.

[In practice](#nova-kingston-sans-in-practice) · [Download](#download-nova-kingston-sans-210) · [Coverage](#family-and-coverage) · [Build instructions](docs/Build.md) · [Design specification](docs/Specification.html) · [Validation manifest](tests/manifest.csv) · [Licence](#licensing-and-attribution)

## Nova Kingston Sans in practice

### Growing in Colour

| Daylight | Blacklight |
| --- | --- |
| [![Growing in Colour with a smiling child painted in daylight colours](docs/samples/growing-light.svg)](docs/samples/growing-light.svg) | [![Growing in Colour with the same portrait in blue, violet and crimson](docs/samples/growing-dark.svg)](docs/samples/growing-dark.svg) |

*Growing in Colour* pairs the same portrait of Nala with two kinds of light. Bold and SemiBold fill the same width at different sizes, keeping the natural spacing of both lines. In the invitation below the portrait, a single italic *a* picks up the colour of the second line.

### Kingston After Dark

The *Kingston After Dark* concert poster takes a different approach to matching line lengths. Bold fills the width of the harbour scene. Extra space between the letters brings the smaller SemiBold line out to the same edges.

[![Kingston After Dark concert poster with an illustrated view of the city lights reflected in Kingston Harbour at dusk](docs/samples/poster.svg)](docs/samples/poster.svg)

### On screen

*Needle Drop* brings a collection of Jamaican singles to Island Radio and the n-os player.

**Music player.** In light and dark mode, Bold brings the current track forward. Regular carries the queue, and Monospace keeps the playback times aligned as the seconds change.

[![Light and dark n-os music players showing Needle Drop and the next two tracks](docs/samples/player.svg)](docs/samples/player.svg)

**Island Radio.** The stacked title echoes the rounded forms of a record and its label. The same family sets the navigation, programme description and schedule.

[![Island Radio home page with Needle Drop beside a vinyl record on a colourful sleeve](docs/samples/radio.svg)](docs/samples/radio.svg)

### In the editor and terminal

**Nova Kingston** is the umbrella name for our typefaces. **Nova Kingston Sans** is the sans serif family. In compact interfaces, **Nova Kingston Sans Mono** is the short label for its Monospace style. To select it in an application, look for Monospace in the Nova Kingston Sans family.

The editor shows the Swift code that formats track times. The terminal lines up each title, duration and playback state. Both use the same 1,240-unit grid. Look at the base of **i** and the curved foot of **l** in *public*.

[![Swift editor showing a track and its duration in Nova Kingston Sans Mono](docs/samples/editor.svg)](docs/samples/editor.svg)

[![Terminal showing the Island Radio queue and volume in aligned columns](docs/samples/terminal.svg)](docs/samples/terminal.svg)

**Using the samples** — You can use the fonts commercially in your own designs. The [gallery artwork licence](docs/samples/LICENSE.txt) allows noncommercial sharing and adaptation of the mockups, posters and embedded images. Commercial reuse of the artwork requires prior written permission.

## The design behind the letters

*Nova* means new. In Kingston, Jamaica’s capital, you can hear that idea of renewal in the music. A familiar rhythm takes on a different character each time a new voice rides it.

Look at **Kingston**. The two **n**’s carry the beat. Between them, the **g** swings below the baseline and the **s** curls back on itself. Broad capitals give a dance poster presence across the street. At reading size, rounded terminals and open counters bring warmth and clarity to a line of text.

Regular, SemiBold, Bold, Italic and Monospace share a common design. In **BANK**, the nearly level waist of B leads into the arch of A. The diagonal of N sweeps down to the right and the upper arm of K answers it in the opposite direction.

The [readability guide](docs/Specification.html#readability) illustrates the proportional scale, fixed grid and centred delimiters. The [construction diagrams](docs/Specification.html#drawing) show how the arches and diagonals meet.

### Four influences in the lettering

[**Chiron GoRound TC**](resources/chiron/) supplied the starting outlines. Its rounded stroke endings informed the soft caps of the **H** and the way curves flow into straight strokes. That shared construction connects the Latin and East Asian forms.

[**Proxima Nova**](https://www.marksimonson.com/fonts/view/proxima-nova/) inspired the balance between simple geometry and comfortable reading proportions. Compare the round **o** with the narrower **n** and the open mouth of the **e**.

[**Gotham**](https://www.typography.com/fonts/gotham) inspired the directness of the capitals. The wide stance of the **H** and the clear horizontal arms of the **E** give short labels the confidence of street lettering.

The distinctive arches of the [**Panama Country Brand**](https://panama.pa/en/brand-toolkit/) inspired the crossbar of the capital **A**. It rises gently between the two legs and curves into each, a nod to Panama’s role in bringing the world together by connecting the Atlantic and Pacific oceans.

## Use the fonts

### Changes in 2.1.0

Regular, SemiBold, Bold and Italic are 8% larger at the same nominal size. Monospace moves from 1,600 to 1,240 units per cell, with revised stems, taller capitals and aligned numerals. Parentheses, brackets and braces now sit evenly around the text in all five styles.

**Upgrading from 2.0.1.** Check line breaks, wrapping and terminal column counts in existing layouts. The family names and Unicode coverage are unchanged.

After editing `docs/Specification.html.in`, run `make specification`. After editing `docs/samples/templates/`, run `make update-samples`. Each command refreshes its font prerequisites as needed and checks its own outputs before publication. Neither creates a release or replaces the full validation report.

The default build regenerates the specification and README artwork from the release fonts. It publishes them after validation and archive verification. The [design specification](docs/Specification.html) includes the generated diagrams, measurements and type samples. Keep `docs/fonts/` alongside it to read it offline from a checkout. For a single file to share, use `build/docs/Specification.html`.

### Download Nova Kingston Sans 2.1.0

Open [version 2.1.0 on GitHub](https://github.com/nneko/nova-Kingston-sans/releases/tag/v2.1.0) and expand **Assets**. Choose the archive for your project. You only need both if you work on desktop and web projects.

| Download | Use it for |
| --- | --- |
| [`Nova-Kingston-Sans-2.1.0-OTF.zip`](https://github.com/nneko/nova-Kingston-sans/releases/download/v2.1.0/Nova-Kingston-Sans-2.1.0-OTF.zip) | Desktop apps, documents, presentations, design and print |
| [`Nova-Kingston-Sans-2.1.0-WOFF.zip`](https://github.com/nneko/nova-Kingston-sans/releases/download/v2.1.0/Nova-Kingston-Sans-2.1.0-WOFF.zip) | Websites and browser-based applications |

Extract the ZIP and open its versioned folder. Each archive contains 80 fonts, a format-specific `README.txt` and licence notices. Keep `LICENSE`, `UNICODE-LICENSE.txt`, `SOURCES.md` and the `licences/` directory with the fonts when redistributing them.

### Choose the fonts you need

Start with **Nova Kingston Sans**. The base family includes Latin and extended Latin, Greek, Cyrillic, Arabic, Hebrew, Japanese kana, Korean Hangul and a core set of Han ideographs. Add companion families for the other scripts in your text. For example, a document in English, Arabic and Tamil needs the base family and **Nova Kingston Sans Extended South**.

Both formats include Regular, SemiBold, Bold, Italic and Monospace. Each archive has five base fonts and 75 companions. Choose just the families and styles you use.

### Desktop use

1. Extract the OTF archive. The five base filenames start with `NovaKingstonSans-`, for example `NovaKingstonSans-Regular.otf`. Companion filenames start with `NovaKingstonSansExtended`.
2. Select the base styles you need. On Windows, right-click and choose **Install**. On macOS, add the files in **Font Book**. On Linux, use your font manager or copy the files to `~/.local/share/fonts/` and run `fc-cache -f`.
3. Add matching companion styles for your text. For example, install `NovaKingstonSansExtendedSouth-Regular.otf` for Tamil alongside the Regular base font.
4. Reopen your application and select **Nova Kingston Sans**. If the application lets you choose fallback fonts, list the base family first and the companions after it. Otherwise, select the companion directly for the relevant passage.

### Web use

Extract the WOFF archive and copy only the files you need to your web server. Serve them as `font/woff`. The example uses `/fonts/` as the public path. Adjust the URLs to match your site. It pairs the base family with Extended South for English and Tamil.

```css
@font-face {
  font-family: "Nova Kingston Sans";
  src: url("/fonts/NovaKingstonSans-Regular.woff") format("woff");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: "Nova Kingston Sans Extended South";
  src: url("/fonts/NovaKingstonSansExtendedSouth-Regular.woff") format("woff");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}

body {
  font-family: "Nova Kingston Sans", "Nova Kingston Sans Extended South", sans-serif;
}

:lang(ta) {
  font-family: "Nova Kingston Sans Extended South", "Nova Kingston Sans", sans-serif;
}
```

Mark the language of each passage so the browser can apply the Tamil rule and the appropriate text shaping.

```html
<p lang="en">Good morning</p>
<p lang="ta">காலை வணக்கம்</p>
```

For each additional style, add an `@font-face` rule for the corresponding file in each family you use. Set SemiBold to weight 600, Bold to 700 and Italic to weight 400 with `font-style: italic`. Give Monospace a separate family name so it can be selected independently of Regular.

## Family and coverage

The expanded source review maps 141,602 distinct Unicode code points across the base and fifteen companion groups per style. Shared characters count once. The [style guide](docs/Specification.html#repertoire) describes script conventions and partial coverage. The [source notes](source/README.md) explain how the groups fit together.

### Extended family coverage

Each name below follows **Nova Kingston Sans** in the font menu. The table lists representative coverage. See the [script guide](docs/Specification.html#repertoire) for coverage limits and the [family manifest](source/family.json) for the source groups.

| Extended family | Writing systems and characters |
| --- | --- |
| Extended Indic | Devanagari, Bengali, Gujarati, Gurmukhi and Odia |
| Extended South | Tamil, Telugu, Kannada, Malayalam and Sinhala |
| Extended Southeast | Thai, Lao, Khmer, Myanmar, Balinese, Javanese and Tai Tham |
| Extended Caucasus | Armenian, Georgian and Syriac |
| Extended Ethiopic | Ethiopic |
| Extended Asian | Yi, Tangut, Mongolian and Tibetan |
| Extended African | Vai, Bamum and Adlam |
| Extended American | Canadian Aboriginal syllabics and Cherokee |
| Extended HanOne | Additional Han ideographs, including the first part of CJK Extension B |
| Extended HanTwo | Additional Han ideographs from U+2A0E3 onward, including later extensions |
| Extended Historic | Egyptian hieroglyphs, cuneiform and selected seal script characters |
| Extended Letters | Additional letters, modifiers, Runic, Ogham and historical numerals |
| Extended Mathematics | Mathematical symbols and operators |
| Extended Symbols | Braille patterns, phonetic marks, geometric forms and outlined characters |
| Extended Signs | Additional signs, pictographs and legacy computing symbols |

## Build from source

Linux and macOS share one build and validation suite. The full suite uses a C++17 compiler, HarfBuzz and FreeType. Follow the [build and validation guide](docs/Build.md) to prepare Python and reproduce the release. Run the following commands from the repository root after setup.

```sh
make
```

For a clean release with profiling and logging, run

```sh
make clean && make PROFILE=1
```

The release runs in parallel and streams standard output, errors and total timing to the terminal and to a new `build/logs/build-YYYYMMDD-HHMMSS-PID.log`. A failed build or a failed log write returns a nonzero exit status. Plain `make`, `make master`, `make release` and `make diagnose` log automatically. Profiling adds per-command timings in `build/profile/timings.jsonl`.

`make clean` keeps the console logs. It clears the profile, validation reports, caches and generated releases. Use `make clean-all` to remove all of `build/`, including the logs.

Run `make` again after edits. It reuses unchanged fonts and runs the default regression suite on every invocation. The first run after installing the incremental build update creates a local cache. Use `make clean` only when you want to start from scratch. See [incremental builds](docs/Build.md#incremental-builds) for details.

Each format contains five base fonts and 75 companions. Open `build/README.md` to see the regenerated artwork alongside the current specification. The default build [packages both formats](docs/Build.md#create-release-archives) with their notices in `build/dist/`. After validation and packaging succeed, the build refreshes `docs/Specification.html`, its five subsets in `docs/fonts/`, `docs/banner.svg` and all seven linked gallery SVGs automatically. Edit `docs/Specification.html.in` and `docs/samples/templates/` for permanent changes. Each style must cover the exact 141,602 assigned code points approved for 2.1.0 across its sixteen groups. A substitution fails even if the count stays the same. Full Unicode coverage remains a separate goal checked by `make unicode-check`. The five core fonts in `build/core/` are intermediate files for compilation and testing.

| Command | Result |
| --- | --- |
| `make outlines` | Compile all SVG outlines into five generated CFF files in `build/outlines/` |
| `make otf` | Build all 80 desktop fonts in `build/opentype/` with their licence notices. |
| `make woff` | Build all 80 OTFs and package their 80 WOFF counterparts in `build/woff/`. |
| `make` or `make master` | Build both formats, regenerate the gallery and specification, run the release checks, snapshot the docs and package both ZIPs. |
| `make samples` | Render and check the banner and all seven gallery images under `build/docs/`. |
| `make update-samples` | Validate and publish only the README banner and seven gallery SVGs. |
| `make specification` | Validate and publish only `docs/Specification.html` and its five WOFF subsets in `docs/fonts/`. |
| `make stage-specification` | Preview both specification formats and stage the gallery under `build/` without publishing. |
| `make all` | Build 80 OTFs and 80 WOFFs without running the test suite. |
| `make test-version` | Verify SHA-256 checksums and source metadata for all core and distributed files. |
| `make test-distribution` | Verify the file inventory, versions, Unicode mappings, licence notices and OTF/WOFF table equivalence. |
| `make diagnose` | Update the local fonts and collect all release check results without packaging ZIPs. |
| `make release` | Run the default suite and extended family checks, then package verified OTF and WOFF ZIPs in `build/dist/`. |
| `make clean` | Clear generated outputs and retain `build/logs/`. |
| `make clean-all` | Delete the entire `build/` directory, including console logs. |
| `make review` | Generate manual inspection SVGs and the interactive checklist from local CSV references |
| `make test` | Build both formats and run the regression suite |
| `make test-all` | Include rendering, geometry and optical comparisons against bundled fonts |
| `make test-all-csv` | Run the same suite using verified CSVs without reference downloads |
| `make test-heights` | Check the Latin guides and measure the bundled reference fonts |
| `make test-heights-csv` | Check the same guides using the saved reference measurements |
| `make docs` | Generate a new documentation snapshot under `build/docs/` without replacing existing files. |
| `make family` | Build the same expanded OTF set as `make otf`. |
| `make family-check` | Check shaped text, coverage and the exact accepted geometry inventory. New or changed observations require review. |
| `make -k release-check` | Run the core and expanded tests and enforce full Unicode coverage. The review sources currently fail this gate. |
| `make banner` | Draw the README specimen from compiled glyphs in `build/banner.svg` |

### Diagnosing failures

Both `make diagnose` and `make release` report failed and blocked checks together in `build/validation/summary.json`. Each completed check has a separate log. A failed check prevents publication. Build failures stop immediately.

### Build performance

`make release` selects a worker count from the available processors and physical memory. It runs the default and extended family checks before packaging the desktop and web archives. Every test still runs on an incremental release.

```sh
make release JOBS=4 PROFILE=1
```

Use `JOBS=1` for serial execution. Use `PROFILE=1` to print elapsed times and append command timings to `build/profile/timings.jsonl`. The validation cache stores parsed sources and raw measurements under `build/cache/`. It never stores test pass decisions. See [Build performance](docs/Build.md#build-performance) for cache controls and repeatable timing comparisons.

## Project files

The [SVG sheets](source/) provide the outlines. Each style has XML metadata in `metadata.ttx` and OpenType positioning rules in `spacing.fea`. Every glyph is compiled from SVG. Generated CFF files live in `build/outlines/`. Historical comparison data is used only for validation and review. The [manifest](tests/manifest.csv) records the accepted mappings and their 99 validation batches.

## Licensing and attribution

The [root LICENSE](LICENSE) sets out the terms for the fonts, tooling and gallery artwork. SIL OFL 1.1 covers the Chiron-derived font software, including modified outlines, source fonts and distributed fonts. BSD 3-Clause applies to independently authored project tooling. Both font formats ship with the root LICENSE.

The [source credits](source/SOURCES.md) identify the Noto contributions to the expanded family. Keep the [licence notices](resources/licences) with the sources.

The [sample artwork](docs/samples/LICENSE.txt) has separate noncommercial terms. Keep the notice with copies and identify any changes. These terms also cover images extracted from the SVGs.

Reference families retain their own terms. See the [reference inventory](resources/Sources.csv) and the LICENSE in each family directory.
