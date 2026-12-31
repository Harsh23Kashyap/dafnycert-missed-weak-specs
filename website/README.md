# website

One-page study site (Vite and TypeScript) with the estimator bench. Every number comes from `../claims.json` or is computed in the browser from the shipped per-method records in `public/data.json`.

```bash
npm ci
npm run build      # build/project_data.py writes public/data.json, then vite writes dist/
npm run check      # data projection check
npm run preview    # 127.0.0.1 only
```

`SITE_URL` sets the absolute social preview and canonical URLs. `SITE_BASE` sets the base path and defaults to `/`. The public site is accessible by direct link. The build emits a crawl-blocking `robots.txt` and leaves the homepage marked `noindex`. Design records: UI-SPEC.md, TASTE_REVIEW.md, UNSLOP_REVIEW.md, UI-REVIEW.md. Files in `public/vendor/taste/` are unedited taste-skill 2.5.1 files (MIT).
