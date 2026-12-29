# POL Horizon

[**Open the interactive dashboard**](https://salemmorelli1.github.io/pol-horizon/) · [Model and validation](docs/model.md) · [Controls](docs/controls.md) · [GitHub checks](https://github.com/salemmorelli1/pol-horizon/actions/workflows/ci.yml)

Which parts of a busy coastal region are likely to reach capacity over the next three days? POL Horizon gives a transport planner a 72-hour view of maritime and aviation traffic with hourly predictions, uncertainty ranges and downloadable forecasts.

[![Meridian Bay maritime forecast with seven sectors, an hourly outlook and a 72-hour timeline](docs/dashboard.webp)](https://salemmorelli1.github.io/pol-horizon/)

**Meridian Bay is fictional.** The public dashboard replays 47,040 synthetic hourly sector counts. It contains no live feeds, individual identifiers or trajectories. Dates, geography and capacities belong to the simulation.

## Try a forecast

1. Open **Maritime** at hour **+9**. Port Meridian expects 46.5 movements with a 90% predictive interval of 35–58. The model assigns a 76% chance to reaching its threshold of 42 movements.
2. Select **North Sound**. Compare its probability with its share of regional traffic. The two numbers answer different questions.
3. Press **Play** or drag the timeline. The bars show total expected movements for the region. Each column shows a sector mean, and its color indicates the chance of reaching capacity.
4. Switch to **Aviation**, sort by probability and open **Model report**. Download the CSV to inspect all 504 sector-hours in this domain.

## Nintendo Switch Pro

Pair the controller or use a USB data cable. Open the dashboard, focus the tab, then press and release a button. Press **+** for the [control guide](docs/controls.md) or **−** to check the live inputs and adjust bindings.

Pan with the left stick, rotate or tilt with the right stick and zoom with the D-pad. Use **L / R** to change sectors, **ZL / ZR** to step through the 72 forecast hours and **A** to focus a sector. Press **X** to switch domains and **Y** to play or pause. Mouse, touch, keyboard and standard Xbox and PlayStation layouts remain available.

## Run on Windows with Git Bash

The static dashboard opens offline after download. These commands keep an existing folder intact.

```bash
(
  set -e
  mkdir -p "$HOME/GitHub"
  cd "$HOME/GitHub"
  if [[ ! -e pol-horizon ]]; then
    git clone https://github.com/salemmorelli1/pol-horizon.git
  fi
  cd pol-horizon
  bash scripts/06-pol-horizon.sh open
)
```

If you downloaded a ZIP, extract it and open `src/pol_horizon/web/index.html`. You can also run the script from the extracted folder. It finds the project relative to its own location, even if the folder name ends in a commit hash.

### Optional local API and tests

Use Python 3.11 or newer. The setup script prefers Python 3.12 on Windows. It creates a project-local `.venv`, installs development dependencies and runs the tests. Run these commands from the repository root.

```bash
bash scripts/06-pol-horizon.sh setup
bash scripts/06-pol-horizon.sh run
```

Open [the local dashboard](http://127.0.0.1:8006/) or [interactive API documentation](http://127.0.0.1:8006/docs). The terminal stays busy while the server is running. Press **Ctrl+C** to stop it. Run `bash scripts/06-pol-horizon.sh test` to repeat the Python checks.

| Local endpoint | Output |
| --- | --- |
| `GET /healthz` | Service status |
| `GET /api/forecast?domain=maritime&hour=9` | Seven sectors and the regional predictive interval |
| `GET /api/forecast.csv?domain=aviation` | All 72 forecast hours for the chosen domain |
| `GET /api/validation` | Held-out errors, coverage and probability bins for both domains |

Docker users can run `docker compose up --build --wait` and visit the same local address. Run `docker compose down` to stop it. The service runs as an unprivileged user with a read-only filesystem and a loopback port binding.

## What the model learned

For each weekly hour and sector, a Gamma–Poisson model borrows information from the same time on other days. It estimates a distribution over the next count and a Dirichlet distribution over sector shares. The model report compares predictions with the same hour a week earlier.

| Synthetic rolling test | Maritime | Aviation |
| --- | ---: | ---: |
| Scored sector-hours | 2,352 | 2,352 |
| Mean absolute error, movements per hour | 3.180 | 3.553 |
| Previous-week error, movements per hour | 4.409 | 4.854 |
| 90% predictive interval coverage | 92.94% | 91.33% |
| Brier score for reaching capacity | 0.04791 | 0.04980 |

Each forecast in the two-week test uses counts known at its issue time. The generator has stable weekly cycles, so this comparison describes one favorable synthetic scenario. Real traffic would require separate validation. See [the derivation, evaluation protocol and limitations](docs/model.md).

## Reproduce the analysis

The following example uses a fresh Bash shell in the project root after `setup`. On macOS or Linux, activate `.venv/bin/activate` instead.

```bash
source .venv/Scripts/activate
mkdir -p dist
pol-horizon evaluate
pol-horizon generate --output dist/counts.csv
pol-horizon evaluate --input dist/counts.csv
pol-horizon snapshot --output dist/snapshot.js
pol-horizon serve --input dist/counts.csv --port 8006
```

File creation refuses to overwrite existing outputs. Choose a fresh filename when repeating it. The default seed is 2026. The `generate` and `snapshot` commands accept `--seed`. A local CSV stays on the local machine. The public release uses only the checked-in synthetic snapshot.

The CSV schema is fixed. These rows illustrate the format and are only a fragment of a dataset.

```csv
timestamp_utc,domain,sector,count
2026-08-03T00:00:00Z,maritime,M01,22
2026-08-03T00:00:00Z,aviation,A01,14
```

Use whole UTC hours, nonnegative integer counts below one million and sector codes M01–M07 or A01–A07. Include both domains, at least four weeks of history, complete training hours and paired evaluation hours for both domains. The reader accepts at most 150,000 rows and 32 MiB. DuckDB collapses identical rows. Conflicting counts for the same key fail validation. An incomplete hour is omitted from that domain. See the [input implementation](src/pol_horizon/ingestion/counts.py).

## Implementation and release

- [Python model](src/pol_horizon/models/seasonal.py) and [chronological evaluation](src/pol_horizon/evaluation/benchmark.py) use NumPy and SciPy. H3 supplies hexagon geometry on the fictional drawing plane.
- [The snapshot builder](src/pol_horizon/snapshot.py) produces one portable data file. [FastAPI](src/pol_horizon/api/main.py) reads the same data as the [browser application](src/pol_horizon/web).
- Canvas draws the map, SVG draws the sector chart, and the browser Gamepad API controls the view. This keeps GitHub Pages static and lets the same directory run from disk without a Python server, map keys or external tiles.

For development, activate the virtual environment and run the following checks.

```bash
python -m pytest -q
ruff check .
ruff format --check .
mypy src
python -m pip install ".[browser]"
python -m playwright install chromium
python scripts/build_pages.py
python scripts/browser_smoke.py
```

[CI](.github/workflows/ci.yml) verifies Python 3.11–3.13, Windows Git Bash, the Docker service and Chromium. The browser test covers both domains, map selection, the timeline, CSV downloads, emulated gamepad input and eight viewport sizes.

The Pages source is the root of `gh-pages`. To prepare a release, build `dist/site` and run the browser checks. Publish only its seven dashboard assets and `.nojekyll` to the Pages branch. A push to `main` runs verification and leaves the existing Pages release in place. On matching releases CI also exercises the public URL.
