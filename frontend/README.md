# Banking Intelligence • static frontend

Run from this directory with Python 3.11 and Node.js (tested with 25.2.1). The standard-library exporter reads the sibling hosted snapshot and Phase 6.4 CSVs. No connection or environment file is required.

```sh
npm ci
python3 export.py
npm run build
npm run preview -- --port 4178 --strictPort
```

Open http://localhost:4178/. For development use npm run dev. Data is regenerated locally under public/data. Never point a public host at the project root. Only dist/ is the built site. For a GitHub Pages project subdirectory build with npm run build -- --base=/banking-intelligence-platform/. Hash navigation requires no server rewrites.

## Evidence

- Run python verify.py with the existing hosted Python dependencies to compare all sector quarters and sample peer cohorts against dashboard/data.py.
- With the production preview running, use a test environment with Playwright for Python and Chromium installed, then run python browser_check.py.
- Bank shards use certificate modulo 128. Peers use known values in the same quarter, asset band and population, removing the selected certificate before calculating medians. Rank ties use ascending certificate. Missing values stay null.
- The skyline uses a projected 3D grid rendered in SVG. It shows up to 225 banks with reported assets. Height is proportional to the square root of assets scaled within each view. Locations have no geographic interpretation. The ranking table reports exact USD thousands.
- The release 6.3.1 model is retrospective and unsuitable for operational default or failure decisions. Capacity metrics come from the recorded evaluation. See the parent README for FDIC attribution and FRED terms. No FRED observations are bundled.

Refresh the generated data and repeat the comparisons when source files change. This release targets the current frozen dates and counts. Check the quarter labels, coverage text and assertions before extending the date range. GitHub Pages publishes the root of the separate gh-pages branch. Updates to main alone do not republish the atlas.

## Production verification

Build with the project prefix and run the test from a second shell in this directory.

```sh
npm run build -- --base=/banking-intelligence-platform/
npm run preview -- --base=/banking-intelligence-platform/ --port 4191 --strictPort
```

```sh
SITE_URL=http://localhost:4191/banking-intelligence-platform/ python browser_check.py
SITE_URL=https://huseinhaji.github.io/banking-intelligence-platform/ python browser_check.py
```

Publish only the tested contents of dist/ with an empty .nojekyll file. Keep font licenses alongside the static files and record the main source commit in the release commit message.
