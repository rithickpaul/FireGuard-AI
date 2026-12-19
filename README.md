# FireGuard AI — Hackathon MVP

A runnable prototype for the **Fireline** mission concept. It demonstrates:
- Environmental-condition risk scoring using an explainable heuristic.
- A simplified grid-based fire-spread visual simulation.
- Illustrative resource-staging recommendations.
- A responsive web dashboard.

## Important limitations
This is a hackathon demonstration, **not** a validated wildfire prediction system. The risk score is a hand-designed heuristic, not a trained ML model. The spread model is deliberately simplified and is not physics-based. Do not use it for real emergency decisions or crew deployment. Use official incident-command guidance and validated local data in real operations.

## Run on macOS

```bash
cd FireGuard-AI
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

Open http://127.0.0.1:8000

API docs: http://127.0.0.1:8000/docs

## Suggested hackathon upgrades
1. Replace the heuristic with a model trained and validated on the organisers' supplied dataset.
2. Use real weather, terrain, fuel and vegetation layers supplied or approved by the organisers.
3. Replace the grid demo with a calibrated spread model if the brief and data support it.
4. Optimise staging with actual crew, water, access, safety and travel-time constraints.
5. Add source timestamps, uncertainty ranges, model evaluation and a clear human-approval workflow.

## Team workflow
- One person: frontend/dashboard.
- One person: backend/API and data.
- One person: model and simulation.
- One person: testing, data research, integration and pitch (adjust for team size).
