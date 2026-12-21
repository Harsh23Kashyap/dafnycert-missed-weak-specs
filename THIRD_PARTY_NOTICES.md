# Third-party notices

## Research artifact

- DafnyCert artifact, Zenodo record 10.5281/zenodo.23326759, MIT licence. Its released run outputs and E1 records are read as data; the study site ships a projection of the per-method E1 rows in `website/public/data.json`. No artifact code is copied into this package.
- Paper: Silva, Amaral, Martins and Mendes, "DafnyCert: Certifying Specification Strength in Dafny", arXiv:2611.15548v1. Cited, not redistributed.

## Website

- taste-skill 2.5.1 by Leonxlnx (https://github.com/Leonxlnx/taste-skill), MIT licence, copyright 2026 Leonxlnx. The licence text ships beside the files in `website/public/vendor/taste/LICENSE`. Thirteen files are copied unedited from the release's `assets/` folder (byte-identical with the local 2.5.1 copy; the upstream commit hash was not recorded). The page's own palette, type and figures sit in `website/src/style.css` on top of them.
  - `website/public/vendor/taste/moments/lib.js`
  - `website/public/vendor/taste/moments/moments.js`
  - `website/public/vendor/taste/moments/word-highlight/moment.js`
  - `website/public/vendor/taste/moments/word-highlight/moment.css`
  - `website/public/vendor/taste/system.css`
  - `website/public/vendor/taste/system.js`
  - `website/public/vendor/taste/motion/motion.css`
  - `website/public/vendor/taste/motion/motion.js`
  - `website/public/vendor/taste/layout/layout.css`
  - `website/public/vendor/taste/layout/layout.js`
  - `website/public/vendor/taste/ui/ui.js`
  - `website/public/vendor/taste/ui/base.css`
  - `website/public/vendor/taste/ui/cards.css`
- Lucide icons (https://lucide.dev), ISC licence: SVG paths inlined in `website/index.html` and `website/src/bench.ts`.
- Epilogue (variable) through `@fontsource-variable/epilogue` 5.3.1 and Spectral through `@fontsource/spectral` 5.3.1, both SIL Open Font License 1.1 (the npm packages carry the licence text). Since 12 Dec the latin subsets (`epilogue-latin-wght-normal.woff2`, `spectral-latin-400-normal.woff2`) are copied unchanged from those packages into `website/public/fonts/` with their licence texts (`OFL-Epilogue`, `OFL-Spectral`, the packages' LICENSE files unchanged) and preloaded; no font is loaded from a third-party server.
- Vite and TypeScript (MIT and Apache 2.0), build tools only; nothing from them ships in the page beyond Vite's generated module loader.

## Design and review method

- unslop by Damir Sokolovsky (https://heydamir.design/unslop), CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Its passes, signs and tokens guided `website/UNSLOP_REVIEW.md`; no text from it is copied into the site.
- The slop-check rubric used in `website/UNSLOP_REVIEW.md` adapts unslop's "Signs of slop" (CC BY 4.0, credit as above).
