"""Offline Blackout mission engine.

Accepted observation CSV columns:
  event_step,available_step,x,y,observation,source,confidence
observation: burning | affected | unaffected | 0..1 probability

Accepted unit CSV columns:
  unit_id,x,y,available_from_step,range_cells,capacity
No units are created by this module; only uploaded units are considered.
"""
from __future__ import annotations
import csv, io, math
from collections import defaultdict
from typing import Any

GRID = 64
CELL_M = 100
STEP_MINUTES = 10

class DataError(ValueError):
    pass

def _int(row, key, default=None):
    try: return int(row[key])
    except (KeyError, TypeError, ValueError):
        if default is not None: return default
        raise DataError(f"Missing or invalid integer field: {key}")

def _float(row, key, default=None):
    try: return float(row[key])
    except (KeyError, TypeError, ValueError):
        if default is not None: return default
        raise DataError(f"Missing or invalid numeric field: {key}")

def parse_observations(raw: bytes) -> list[dict[str, Any]]:
    try: rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    except UnicodeDecodeError as e: raise DataError('CSV must be UTF-8 encoded.') from e
    required = {'event_step','available_step','x','y','observation','source','confidence'}
    if not rows: raise DataError('Observation CSV contains no data rows.')
    if not required.issubset(rows[0]): raise DataError('Observation CSV needs columns: '+', '.join(sorted(required)))
    out=[]
    for n,r in enumerate(rows, start=2):
        x,y=_int(r,'x'),_int(r,'y'); event=_int(r,'event_step'); avail=_int(r,'available_step')
        conf=_float(r,'confidence')
        if not (0<=x<GRID and 0<=y<GRID): raise DataError(f'Row {n}: x and y must be within 0..63.')
        if event<0 or avail<0 or conf<0 or conf>1: raise DataError(f'Row {n}: invalid step or confidence.')
        raw_obs=(r.get('observation') or '').strip().lower()
        if raw_obs in {'burning','fire','active'}: p_burn=1.0; p_aff=1.0
        elif raw_obs in {'affected','burned','burnt'}: p_burn=0.0; p_aff=1.0
        elif raw_obs in {'unaffected','unburned','safe','no_fire'}: p_burn=0.0; p_aff=0.0
        else:
            try: p_burn=float(raw_obs)
            except ValueError: raise DataError(f'Row {n}: observation must be a state label or probability 0..1.')
            if not 0.0 <= p_burn <= 1.0: raise DataError(f'Row {n}: probability observations must be within 0..1.')
            p_aff=p_burn
        out.append({'event_step':event,'available_step':avail,'x':x,'y':y,'p_burning':p_burn,'p_affected':p_aff,'source':(r.get('source') or 'unknown').strip() or 'unknown','confidence':conf})
    return out

def parse_units(raw: bytes) -> list[dict[str, Any]]:
    try: rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    except UnicodeDecodeError as e: raise DataError('Unit CSV must be UTF-8 encoded.') from e
    required={'unit_id','x','y','available_from_step','range_cells','capacity'}
    if not rows: raise DataError('Unit CSV contains no data rows.')
    if not required.issubset(rows[0]): raise DataError('Unit CSV needs columns: '+', '.join(sorted(required)))
    out=[]; ids=set()
    for n,r in enumerate(rows,start=2):
        uid=(r.get('unit_id') or '').strip(); x,y=_int(r,'x'),_int(r,'y'); avail=_int(r,'available_from_step'); reach=_float(r,'range_cells'); cap=_float(r,'capacity')
        if not uid or uid in ids: raise DataError(f'Row {n}: unit_id must be non-empty and unique.')
        if not(0<=x<GRID and 0<=y<GRID) or avail<0 or reach<0 or cap<=0: raise DataError(f'Row {n}: invalid unit position or constraint.')
        ids.add(uid); out.append({'unit_id':uid,'x':x,'y':y,'available_from_step':avail,'range_cells':reach,'capacity':cap})
    return out

def reconstruct(observations: list[dict], checkpoint: int):
    """Reliability-weighted evidence fusion; future event/arrival packets excluded."""
    cells=defaultdict(list); usable=[]; rejected_future=0
    for o in observations:
        if o['available_step']<=checkpoint and o['event_step']<=checkpoint:
            cells[(o['x'],o['y'])].append(o); usable.append(o)
        else: rejected_future+=1
    burn=[[0.0]*GRID for _ in range(GRID)]; affected=[[0.0]*GRID for _ in range(GRID)]; uncertainty=[[1.0]*GRID for _ in range(GRID)]
    for (x,y),items in cells.items():
        # Later measurement times dominate stale readings; source confidence scales influence.
        weights=[max(.001,o['confidence'])*math.exp(-max(0,checkpoint-o['event_step'])/18) for o in items]
        total=sum(weights)
        burn[y][x]=sum(w*o['p_burning'] for w,o in zip(weights,items))/total
        affected[y][x]=sum(w*o['p_affected'] for w,o in zip(weights,items))/total
        # Disagreement and low confidence both increase uncertainty.
        mean=burn[y][x]; disagreement=sum(w*(o['p_burning']-mean)**2 for w,o in zip(weights,items))/total
        avg_conf=sum(w*o['confidence'] for w,o in zip(weights,items))/total
        uncertainty[y][x]=min(1.0, math.sqrt(disagreement)*2 + (1-avg_conf)*.5 + (1/math.sqrt(len(items)))*.12)
    return burn,affected,uncertainty,usable,rejected_future

def _spread(burn, affected, uncertainty, horizon_steps, wind_direction_deg=90, wind_speed=20, dryness=.65, humidity=35, vegetation=.7):
    # Probability propagation on the required 100 m lattice; a transparent stochastic
    # mean-field approximation, not a calibrated physical fire-behaviour model.
    p=[row[:] for row in burn]; a=[row[:] for row in affected]
    rad=math.radians(wind_direction_deg); wx,wy=math.cos(rad),-math.sin(rad)
    dryness=max(0,min(1,dryness)); humidity=max(0,min(100,humidity)); vegetation=max(0,min(1,vegetation))
    base=max(.015,min(.28,.025 + .11*dryness + .08*vegetation + .0015*min(wind_speed,100) + .001*(100-humidity)))
    for _ in range(horizon_steps):
        nxt=[row[:] for row in p]; na=[row[:] for row in a]
        for y in range(GRID):
            for x in range(GRID):
                if a[y][x]>=.995: continue
                survival=1.0
                for dy in (-1,0,1):
                    for dx in (-1,0,1):
                        if dx==0 and dy==0: continue
                        xx,yy=x+dx,y+dy
                        if not(0<=xx<GRID and 0<=yy<GRID): continue
                        norm=math.hypot(dx,dy); alignment=(dx*wx+dy*wy)/norm
                        wind_factor=max(.45,min(1.8,1+.65*alignment*min(wind_speed/35,1.5)))
                        edge=base*wind_factor*(.72 if norm>1 else 1.0)
                        survival *= (1-min(.92,p[yy][xx]*edge))
                ignition=1-survival
                # Keep cumulative affected probability monotonic.
                na[y][x]=max(a[y][x], a[y][x]+(1-a[y][x])*ignition)
                nxt[y][x]=max(p[y][x]*.42, ignition*.72)
        p,a=nxt,na
    return p,a

def _allocate(units, checkpoint, new30, new60, uncertainty):
    available=[u for u in units if u['available_from_step']<=checkpoint]
    targets=[]
    for y in range(GRID):
        for x in range(GRID):
            threat=.65*new30[y][x]+.35*new60[y][x]
            score=threat*(1+.4*uncertainty[y][x])
            if score>.035: targets.append((score,x,y))
    targets.sort(reverse=True); used=set(); assignments=[]
    for u in available:
        choices=[]
        for score,x,y in targets:
            if (x,y) in used: continue
            d=math.hypot(x-u['x'],y-u['y'])
            if d<=u['range_cells']: choices.append((score/(1+d*.08),score,x,y,d))
        if choices:
            _,score,x,y,d=max(choices)
            used.add((x,y)); assignments.append({'unit_id':u['unit_id'],'target':{'x':x,'y':y},'distance_cells':round(d,2),'threat_score':round(score,4),'capacity':u['capacity'],'status':'candidate_assignment'})
    return assignments

def run_checkpoint(observations, units, checkpoint, wind_direction_deg=90, wind_speed_kmh=20, dryness=.65, humidity_pct=35, vegetation=.7):
    if checkpoint<0: raise DataError('checkpoint_step must be non-negative.')
    burn,affected,uncertainty,usable,rejected=reconstruct(observations,checkpoint)
    p30,a30=_spread(burn,affected,uncertainty,3,wind_direction_deg,wind_speed_kmh,dryness,humidity_pct,vegetation)
    p60,a60=_spread(burn,affected,uncertainty,6,wind_direction_deg,wind_speed_kmh,dryness,humidity_pct,vegetation)
    new30=[[max(0,min(1,(1-affected[y][x])*a30[y][x])) for x in range(GRID)] for y in range(GRID)]
    new60=[[max(0,min(1,(1-affected[y][x])*a60[y][x])) for x in range(GRID)] for y in range(GRID)]
    allocations=_allocate(units,checkpoint,new30,new60,uncertainty)
    def avg(m): return round(sum(map(sum,m))/(GRID*GRID),5)
    def count(m,threshold=.5): return sum(v>=threshold for row in m for v in row)
    return {'grid':{'width':GRID,'height':GRID,'cell_size_m':CELL_M,'step_minutes':STEP_MINUTES},'checkpoint_step':checkpoint,'observations_used':len(usable),'future_or_unavailable_packets_excluded':rejected,'source_count':len(set(o['source'] for o in usable)),'burning_probability':burn,'cumulative_affected_probability':affected,'uncertainty':uncertainty,'newly_affected_probability_30m':new30,'newly_affected_probability_60m':new60,'forecast':{'30m':{'mean_new_area_probability':avg(new30),'cells_ge_50pct':count(new30)},'60m':{'mean_new_area_probability':avg(new60),'cells_ge_50pct':count(new60)}},'resource_candidates':allocations,'model_note':'Offline reliability-weighted observation fusion plus probabilistic mean-field spread. Research prototype; not a validated operational fire model.'}
