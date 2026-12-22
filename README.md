# FireGuard AI — THE BLACKOUT

Offline-first research prototype for the Ooty Hacks Mission 01 bonus challenge, **The Blackout: Resilient Wildfire Intelligence Under Partial Observability**.

## Mission-aligned core

- Required lattice: **64 × 64 cells**, **100 m** per cell, **10-minute** simulation interval.
- Upload observation packets and the supplied existing-unit inventory as CSV.
- Reconstruct per-cell active-burning and cumulative-affected probabilities using confidence- and age-weighted evidence fusion.
- Enforce checkpoint causality: a packet is eligible only when **both** `event_step <= checkpoint_step` and `available_step <= checkpoint_step`.
- Forecast newly affected probability for **30 minutes (3 steps)** and **60 minutes (6 steps)**.
- Generate candidate assignments only for uploaded units that are available and within their supplied range.
- Export the checkpoint output as JSON. The core uses local computation and does not call external services.

## Run locally

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/blackout`. API docs: `http://127.0.0.1:8000/docs`.

## CSV formats currently supported

The mission PDF specifies the benchmark grid, timing, targets and causal packet rule, but it does **not** define the actual organiser file schema. This prototype therefore accepts the following explicit normalized CSV format. Map the official CAL01 / BLIND01 / BLIND02 files to these columns before claiming benchmark compatibility.

### Observation packets (`observation_template.csv`)

| Column | Meaning |
|---|---|
| `event_step` | Simulation step when the measurement was taken |
| `available_step` | Step when the packet became available to the system |
| `x`, `y` | Cell coordinate, each 0–63 |
| `observation` | `burning`, `affected`, `unaffected`, or probability 0–1 |
| `source` | Sensor/source identifier |
| `confidence` | Source-provided confidence 0–1 |

A numeric probability is interpreted as both active-burning and affected evidence. If the official data has distinct fields for these targets, the adapter must be extended to preserve that distinction rather than collapsing them.

### Existing units (`units_template.csv`)

| Column | Meaning |
|---|---|
| `unit_id` | Existing unit identifier |
| `x`, `y` | Current/staging cell coordinate, 0–63 |
| `available_from_step` | Earliest step the unit can be considered |
| `range_cells` | Maximum assignment distance in grid cells |
| `capacity` | Supplied capacity value, retained in the output |

No unit is invented when no unit file is uploaded. The current candidate allocator is a simple greedy nearest-high-threat assignment, not a full constrained optimisation solver. It does not model travel time, crew safety, water depletion, simultaneous tasking, terrain access or other constraints unless they are represented in the uploaded schema and the allocator is extended accordingly.

## API

- `GET /api/health`
- `POST /api/blackout/observations` — multipart CSV upload
- `POST /api/blackout/units` — multipart CSV upload
- `POST /api/blackout/checkpoint` — JSON checkpoint + environmental assumptions
- Legacy demo routes `/api/risk` and `/api/simulate` remain for backwards compatibility; `/api/simulate` is still the old 40×24 illustrative model and is **not** the mission engine.

## Model and limitations

Observation fusion is a transparent weighted mean using packet confidence and exponential measurement-age decay. The spread engine is a probabilistic mean-field neighbour-propagation approximation with a wind-direction bias. It is **not** a validated physical fire-behaviour model and has no learned parameters or calibrated uncertainty. Source confidence is used as supplied; there is no learned source reputation model. The resource allocator is a baseline heuristic.

The mission PDF does not contain the CAL01 / BLIND01 / BLIND02 data, official schema, evaluation metric definitions, or unit inventory. Those files are required to build and verify the exact benchmark adapter, tune on CAL01, and run blind checkpoints. Do not present demo/template results as CAL01 training or blind evaluation results.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The tests verify grid dimensions, checkpoint packet-causality filtering, unit availability, and input validation. They are software tests, not benchmark performance scores.
