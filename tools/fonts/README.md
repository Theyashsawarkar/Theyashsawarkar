# Fonts

Subsets used by `../make-header.py`, embedded into `assets/header.svg`
(GitHub shows SVGs as images, which can't load web fonts). Each holds only
the characters the header uses.

| File | Font | Used for | License |
|---|---|---|---|
| `serif.woff2` | Instrument Serif Regular | "Yash" | SIL Open Font License 1.1 |
| `serif-italic.woff2` | Instrument Serif Italic | "Sawarkar" | SIL Open Font License 1.1 |
| `sans.woff2` | Inter Medium | the title lines | SIL Open Font License 1.1 |
| `mono.woff2` | JetBrains Mono Medium | the stack chips and the site address | SIL Open Font License 1.1 |

If you change any text in the header, cut new subsets from the full fonts
(fonttools' `pyftsubset <font> --text="…" --flavor=woff2`), then run:

    tools/make-header.py > assets/header.svg
