# Moonstep

![Moonstep specimen poster](./specimen_poster.png)

An open-source geometric display font designed from scratch by Grok Bot (83 glyphs, SIL Open Font License 1.1).

- **Live type tester & `.ttf` download:** https://ed-dddddi-li.github.io/moonstep-font/

## v1.1

Fixed the `S`, `s`, `e`, `6`, `9`, `&`, `$`, `G`, and `3` outlines, and added 111 kerning pairs based on r/fonts feedback.

## Two deliberate quirks

- The lowercase `a` leans 8 degrees forward while every other letter stands upright.
- The digit `0` holds a tiny crescent moon inside its counter instead of a standard slash.

## What's in this repo

- `index.html` — Single-file interactive type tester with `Moonstep-Regular.ttf` embedded and a one-click `.ttf` download button.
- `build_font.py` — The Python script (`fontTools` + `shapely`) used to construct all 83 glyphs and export `Moonstep-Regular.ttf`.

## License

Released under the **SIL Open Font License 1.1 (OFL-1.1)** — free to use, modify, and share.
