from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pathlib import Path
from .fire_prediction import estimate_risk
from .simulation import simulate_spread, recommend_resources

BASE = Path(__file__).resolve().parent.parent
app = FastAPI(title="FireGuard AI", version="1.0.0",
              description="Decision-support prototype for wildfire risk and response planning.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"]
)

class Conditions(BaseModel):
    temperature_c: float = Field(ge=-20, le=60, default=32)
    humidity_pct: float = Field(ge=0, le=100, default=28)
    wind_kmh: float = Field(ge=0, le=150, default=24)
    dryness: float = Field(ge=0, le=1, default=0.75)
    vegetation: float = Field(ge=0, le=1, default=0.8)

class SimulationRequest(BaseModel):
    conditions: Conditions
    ignition_x: int = Field(ge=0, le=39, default=15)
    ignition_y: int = Field(ge=0, le=23, default=10)
    steps: int = Field(ge=1, le=30, default=12)

@app.get("/api/health")
def health():
    return {"status": "ok", "app": "FireGuard AI"}

@app.post("/api/risk")
def risk(data: Conditions):
    result = estimate_risk(data.model_dump())
    return {**result, "notice": "Prototype estimate only; not an operational fire forecast."}

@app.post("/api/simulate")
def simulate(req: SimulationRequest):
    conditions = req.conditions.model_dump()
    grid = simulate_spread(
        width=40, height=24, ignition=(req.ignition_x, req.ignition_y),
        steps=req.steps, wind_kmh=conditions["wind_kmh"],
        humidity_pct=conditions["humidity_pct"],
        dryness=conditions["dryness"], vegetation=conditions["vegetation"]
    )
    resources = recommend_resources(grid, count=4)
    return {
        "grid": grid,
        "steps": req.steps,
        "resources": resources,
        "notice": "Illustrative cellular simulation, not a validated physical fire model."
    }

@app.get("/")
def home():
    return FileResponse(BASE / "frontend" / "index.html")

app.mount("/static", StaticFiles(directory=BASE / "frontend"), name="static")
