# Development

[Back to ECGbeats](../README.md)

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

The static app lives in `docs/`. Edit `index.html`, `explorer.css`, `engine.js`
or `explorer.js`, then run `python tools/package_explorer.py`. This builds
the standalone HTML and ZIP. Tests check both against the same source.
The folder can be served directly by GitHub Pages from `main` at `/docs`.

Install Node.js 22 to include the offline checks comparing the browser
implementation with Python. [CI](../.github/workflows/tests.yml) also runs
a Chromium smoke test with Playwright. When reporting a bug, include your
sample rate, command and a small synthetic example. Keep private recordings
and exports out of the repository and issues.
