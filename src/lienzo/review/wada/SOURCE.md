# Source of `colors.json` (T185)

- Book: Sanzo Wada, *A Dictionary of Colour Combinations* (Seigensha): 159 colours, 348 combinations of 2-4 colours.
- Data: `colors.json` from https://github.com/mattdesl/dictionary-of-colour-combinations, commit
  `c142bd0bc8049ea48db4da5eb397981f047e8ef4` (`git ls-remote`, 2026-12-14); compiled first by dblodorn/sanzo-wada.
- Licence: MIT, Matt DesLauriers 2020 (`LICENSE.md`, copied unedited).
- Downloaded 2026-12-14; checked against the raw file at that commit.
- SHA-256 `555f11c32eb8133078fd470dd7d5320533aaa8b636f12fa06a8dd3d0ee2703b4` (`colors.json`, unedited: no colour
  added, removed or adjusted). `review/palettes.py` reads it; `tests/test_t185.py` checks the hash.
- Each colour lists the combinations it belongs to (`combinations`, numbers 1-348 as in the book). A combination's
  colours are taken in their order in the file.
