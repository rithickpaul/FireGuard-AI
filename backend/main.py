from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pathlib import Path
from .fire_prediction import estimate_risk
from .simulation import simulate_spread, recommend_resources
from .blackout import parse_observations, parse_units, run_checkpoint, DataError

BASE = Path(__file__).resolve().parent.parent
app = FastAPI(title="FireGuard AI — The Blackout", version="2.0.0", description="Offline-first wildfire intelligence prototype for partial observability.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
OBSERVATIONS=[]
UNITS=[]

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
class CheckpointRequest(BaseModel):
    checkpoint_step: int = Field(ge=0)
    wind_direction_deg: float = Field(ge=0, le=360, default=90)
    wind_speed_kmh: float = Field(ge=0, le=150, default=20)
    dryness: float = Field(ge=0, le=1, default=.65)
    humidity_pct: float = Field(ge=0, le=100, default=35)
    vegetation: float = Field(ge=0, le=1, default=.7)

@app.get('/api/health')
def health():
    return {'status':'ok','app':'FireGuard AI — The Blackout','mission_grid':'64x64','step_minutes':10,'offline_core':True,'observations_loaded':len(OBSERVATIONS),'units_loaded':len(UNITS)}
@app.post('/api/risk')
def risk(data: Conditions):
    return {**estimate_risk(data.model_dump()),'notice':'Legacy scenario heuristic only; not a benchmark forecast.'}
@app.post('/api/simulate')
def simulate(req: SimulationRequest):
    c=req.conditions.model_dump(); grid=simulate_spread(40,24,(req.ignition_x,req.ignition_y),req.steps,c['wind_kmh'],c['humidity_pct'],c['dryness'],c['vegetation'])
    return {'grid':grid,'steps':req.steps,'resources':recommend_resources(grid,4),'notice':'Legacy 40x24 illustrative simulator. Use /blackout for mission-aligned 64x64 processing.'}
@app.post('/api/blackout/observations')
async def upload_observations(file: UploadFile=File(...)):
    global OBSERVATIONS
    try: parsed=parse_observations(await file.read())
    except DataError as e: raise HTTPException(400,str(e))
    OBSERVATIONS=parsed
    return {'status':'loaded','records':len(parsed),'sources':len(set(o['source'] for o in parsed)),'min_event_step':min(o['event_step'] for o in parsed),'max_available_step':max(o['available_step'] for o in parsed),'message':'Packets loaded in memory. No future packets are used before their checkpoint.'}
@app.post('/api/blackout/units')
async def upload_units(file: UploadFile=File(...)):
    global UNITS
    try: parsed=parse_units(await file.read())
    except DataError as e: raise HTTPException(400,str(e))
    UNITS=parsed
    return {'status':'loaded','units':len(parsed),'message':'Only uploaded units and their supplied constraints will be considered.'}
@app.post('/api/blackout/checkpoint')
def blackout_checkpoint(req: CheckpointRequest):
    if not OBSERVATIONS: raise HTTPException(400,'Upload the observation packet CSV first.')
    try:
        payload=req.model_dump(); checkpoint=payload.pop('checkpoint_step')
        return run_checkpoint(OBSERVATIONS,UNITS,checkpoint,**payload)
    except DataError as e: raise HTTPException(400,str(e))
@app.get('/blackout')
def blackout_page(): return FileResponse(BASE/'frontend'/'blackout.html')
@app.get('/')
def home(): return FileResponse(BASE/'frontend'/'index.html')
app.mount('/static',StaticFiles(directory=BASE/'frontend'),name='static')
