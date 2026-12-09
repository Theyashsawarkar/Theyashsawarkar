# Fonts

The portfolio's fonts (theyashsawarkar.dev), in `src/`. `../build.py`
measures text with them and embeds a subset into each card, holding only the
characters that card uses (GitHub shows SVGs as images, which can't load web
fonts).

| File | Font | License |
|---|---|---|
| `instrument-serif.woff2`, `instrument-serif-italic.woff2` | Instrument Serif | SIL Open Font License 1.1 |
| `inter-400/500/600.woff2` | Inter | SIL Open Font License 1.1 |
| `jetbrains-mono-500.woff2` | JetBrains Mono | SIL Open Font License 1.1 |

Rebuild every card after changing any text in `../build.py`:

    pip install fonttools brotli
    tools/build.py
