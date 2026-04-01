from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .models import Hub, Shipment, Alert, Base, SessionLocal, engine, User, Incident
from .mcts_engine import MCTSEngine
from .optimizer import Optimizer
from .ingestion_layer import IngestionLayer
import json
import random

from .graph_generator import generate_global_routes
from .ais_worker import stream_ais_data, AIS_CONFIG
import asyncio

app = FastAPI(title="ResilioChain API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Schemas for Auth and Reporting
class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str
    employee_id: str
    role: str
    source_hub_id: Optional[int] = None
    destination_hub_id: Optional[int] = None
    current_hub_id: Optional[int] = None

class LoginRequest(BaseModel):
    email: str
    password: str

class IncidentRequest(BaseModel):
    reporter_id: int
    hub_id: int
    category: str
    message: str
    severity: float

class SOSRequest(BaseModel):
    shipment_id: int
    message: str

class ResourceUpdate(BaseModel):
    fuel: Optional[float] = 0
    provisions: Optional[float] = 0
    crew: Optional[int] = 0

# Global State
GLOBAL_ROUTES = {}
ingestion = IngestionLayer()

@app.on_event("startup")
async def startup_event():
    # Start the AIS worker in the background
    asyncio.create_task(stream_ais_data())
    
    # Generate the global routing graph once on startup
    db = SessionLocal()
    try:
        hubs = db.query(Hub).all()
        global GLOBAL_ROUTES
        GLOBAL_ROUTES = generate_global_routes(hubs)
        print(f"Global Routing Graph Generated: {len(GLOBAL_ROUTES)} Shipping Lanes.")
    finally:
        db.close()

app.mount("/static", StaticFiles(directory="frontend"), name="static")

Base.metadata.create_all(bind=engine)

@app.post("/register")
def register_user(req: RegisterRequest):
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == req.email).first()
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        user = User(
            email=req.email,
            hashed_password=req.password, # In production, use bcrypt
            full_name=req.full_name,
            employee_id=req.employee_id,
            role=req.role
        )
        # Voyage Initialization for Sailors
        if req.role == "sailor" and req.source_hub_id and req.destination_hub_id:
            new_voyage = Shipment(
                cargo_type="Electronics/General", # Default for demo
                weight=15000.0,
                deadline=datetime.datetime.utcnow() + datetime.timedelta(days=14),
                status="In Transit",
                current_location_id=req.current_hub_id or req.source_hub_id,
                destination_id=req.destination_hub_id,
                fuel_level=100.0,
                provisions_level=100.0,
                crew_count=20,
                mmsi=f"3531{random.randint(100000, 999999)}"
            )
            db.add(new_voyage)
            db.flush() # Get ID
            user.assigned_shipment_id = new_voyage.id
        
        db.add(user)
        db.commit()
        db.refresh(user)
        return {"id": user.id, "email": user.email, "role": user.role}
    finally:
        db.close()

@app.post("/login")
def login(req: LoginRequest):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == req.email, User.hashed_password == req.password).first()
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        return {
            "id": user.id, 
            "full_name": user.full_name, 
            "role": user.role, 
            "assigned_shipment_id": user.assigned_shipment_id
        }
    finally:
        db.close()

@app.post("/api/v1/incidents")
def report_incident(req: IncidentRequest):
    db = SessionLocal()
    try:
        hub = db.query(Hub).filter(Hub.id == req.hub_id).first()
        if not hub:
            raise HTTPException(status_code=404, detail="Hub not found")
        
        # 1. Update Hub Risk Level
        hub.current_risk = min(1.0, hub.current_risk + req.severity)
        
        # 2. Log Incident
        incident = Incident(
            reporter_id=req.reporter_id,
            hub_id=req.hub_id,
            category=req.category,
            message=req.message,
            severity=req.severity
        )
        db.add(incident)
        
        # 3. Log Alert for Global Monitor
        alert = Alert(
            hub_id=req.hub_id,
            risk_type=req.category,
            severity=req.severity,
            message=f"SAILOR REPORT: {req.category} at {hub.name}. {req.message}"
        )
        db.add(alert)
        db.commit()

        # 4. Trigger Auto-Reroute for affected ships
        recalculate_all_routes()
        
        return {"status": "Incident Logged", "current_risk": hub.current_risk}
    finally:
        db.close()

@app.post("/api/v1/sos")
def trigger_sos(req: SOSRequest):
    db = SessionLocal()
    try:
        shipment = db.query(Shipment).filter(Shipment.id == req.shipment_id).first()
        if not shipment:
            raise HTTPException(status_code=404, detail="Shipment not found")
        
        shipment.status = "EMERGENCY"
        
        # Log Alert
        alert = Alert(
            hub_id=shipment.current_location_id,
            risk_type="SOS",
            severity=1.0,
            message=f"CRITICAL: SOS from RS-{req.shipment_id}. Nature: {req.message}"
        )
        db.add(alert)
        db.commit()
        return {"status": "SOS Broadcasted"}
    finally:
        db.close()

@app.post("/api/v1/shipments/{id}/update-resources")
def update_resources(id: int, req: ResourceUpdate):
    db = SessionLocal()
    try:
        shipment = db.query(Shipment).filter(Shipment.id == id).first()
        if not shipment:
            raise HTTPException(status_code=404, detail="Shipment not found")
        
        shipment.fuel_level = max(0, min(100, (shipment.fuel_level or 100) + (req.fuel or 0)))
        shipment.provisions_level = max(0, min(100, (shipment.provisions_level or 100) + (req.provisions or 0)))
        if req.crew:
            shipment.crew_count = max(0, (shipment.crew_count or 0) + req.crew)
            
        db.commit()
        return {"status": "Resources Updated", "fuel": shipment.fuel_level}
    finally:
        db.close()

@app.post("/config/api_key")
async def set_api_key(api_key: str):
    AIS_CONFIG["api_key"] = api_key
    return {"status": "AISStream Key Updated", "active": True}

@app.get("/status")
def get_system_status():
    return {
        "vanguard": "Online",
        "ais_stream": "Active" if AIS_CONFIG["active"] else "Idle (Pending Key)",
        "db": "Connected (SQLite)"
    }

@app.get("/hubs")
def get_hubs():
    db = SessionLocal()
    try:
        return db.query(Hub).all()
    finally:
        db.close()

@app.get("/shipments")
def get_shipments(role: Optional[str] = None, user_id: Optional[int] = None):
    db = SessionLocal()
    try:
        query = db.query(Shipment)
        if role == "sailor" and user_id:
            user = db.query(User).filter(User.id == user_id).first()
            if user and user.assigned_shipment_id:
                query = query.filter(Shipment.id == user.assigned_shipment_id)
        return query.all()
    finally:
        db.close()

@app.get("/alerts")
def get_alerts():
    db = SessionLocal()
    try:
        return db.query(Alert).order_by(Alert.timestamp.desc()).all()
    finally:
        db.close()

@app.post("/simulate/risk/{hub_id}")
def update_risk(hub_id: int, risk_type: str, severity: float):
    db = SessionLocal()
    try:
        hub = db.query(Hub).filter(Hub.id == hub_id).first()
        if not hub:
            raise HTTPException(status_code=404, detail="Hub not found")
        
        hub.current_risk = severity
        alert = Alert(
            hub_id=hub_id,
            risk_type=risk_type,
            severity=severity,
            message=f"{risk_type} detected at {hub.name}. Severity: {severity*100}%"
        )
        db.add(alert)
        db.commit()
        return {"status": "Alert Logged", "hub": hub.name, "risk": severity}
    finally:
        db.close()

@app.post("/reroute/{shipment_id}")
def reroute_shipment(shipment_id: int, user_role: Optional[str] = None):
    db = SessionLocal()
    try:
        shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
        if not shipment:
            raise HTTPException(status_code=404, detail="Shipment not found")
        
        hubs = db.query(Hub).all()
        hub_ids = [h.id for h in hubs]
        risks = {h.id: h.current_risk for h in hubs}
        
        engine_mcts = MCTSEngine(hub_ids, GLOBAL_ROUTES, risks)
        best_next_id = engine_mcts.solve(shipment.current_location_id)
        
        if best_next_id:
            target_hub = db.query(Hub).filter(Hub.id == best_next_id).first()
            
            # Phase 4 Handshake: If Sailor reroutes, it needs Port Officer Approval
            if user_role == "sailor":
                shipment.status = "Awaiting Approval"
                shipment.approval_needed_from_id = best_next_id
                suggestion = {
                    "next_hub_id": best_next_id,
                    "next_hub_name": target_hub.name,
                    "delay": "4h",
                    "risk_at_dest": f"{int(risks.get(shipment.destination_id, 0) * 100)}%"
                }
                shipment.mcts_suggestion = json.dumps(suggestion)
            else:
                # Direct reroute logic (Vanguard override)
                shipment.current_location_id = best_next_id
                shipment.status = "Rerouted (Global)"
            
            db.commit()
            return {"status": "MCTS Processed", "suggestion": target_hub.name if user_role == "sailor" else "Direct Reroute Applied"}
            
        return {"status": "No viable reroute found"}
    finally:
        db.close()

@app.post("/shipments/{id}/approve")
def approve_berth(id: int, user_id: int):
    db = SessionLocal()
    try:
        shipment = db.query(Shipment).filter(Shipment.id == id).first()
        user = db.query(User).filter(User.id == user_id).first()
        
        if not shipment or not user:
             raise HTTPException(status_code=404, detail="Shipment or User not found")
        
        if shipment.status == "Awaiting Approval" and shipment.mcts_suggestion:
            suggestion = json.loads(shipment.mcts_suggestion)
            shipment.current_location_id = suggestion["next_hub_id"]
            shipment.status = "Rerouted (Handshake)"
            shipment.mcts_suggestion = None
            shipment.approval_needed_from_id = None
            db.commit()
            return {"status": "Berth Approved", "new_location": suggestion["next_hub_name"]}
            
        return {"status": "No approval pending"}
    finally:
        db.close()

@app.get("/optimize/fleet")
def optimize_fleet():
    matrix = [
        [0, 10, 15, 20, 25], # Depot
        [10, 0, 8, 12, 18],
        [15, 8, 0, 10, 14],
        [20, 12, 10, 0, 8],
        [25, 18, 14, 8, 0],
    ]
    data = {'distance_matrix': matrix, 'num_vehicles': 2, 'depot': 0}
    opt = Optimizer(data)
    solution = opt.solve()
    return {"optimized_truck_routes": solution}
@app.post("/simulate/fleet/reevaluate")
def recalculate_all_routes():
    db = SessionLocal()
    try:
        hubs = db.query(Hub).all()
        shipments = db.query(Shipment).filter(Shipment.status == "In Transit").all()
        
        # Build risk map
        risks = {h.id: h.current_risk for h in hubs}
        hub_map = {h.id: h for h in hubs}
        
        engine = MCTSEngine(
            hubs=[h.id for h in hubs],
            routes=GLOBAL_ROUTES,
            risks=risks
        )
        
        for ship in shipments:
            if not ship.current_location_id: continue
            
            # Use MCTS to find best next hub
            best_id = engine.solve(ship.current_location_id)
            
            if best_id and best_id != ship.destination_id:
                target_hub = hub_map[best_id]
                
                # Calculate Advantage Metrics (Simulated for Demo)
                risk_reduction = int((risks.get(ship.destination_id, 0.5) - risks.get(best_id, 0.0)) * 100)
                advantage = f"Risk Mitigated by {max(risk_reduction, 15)}% | Time Saved: 8h | Fuel Optimized"
                
                ship.mcts_suggestion = json.dumps({
                    "next_hub_id": best_id,
                    "next_hub_name": target_hub.name,
                    "delay": "Optimized",
                    "risk_at_dest": f"{int(target_hub.current_risk * 100)}%",
                    "advantages": advantage
                })
                ship.status = "Awaiting Approval"
        db.commit()
        return {"status": "Fleet Optimized", "shipments_evaluated": len(shipments)}
    finally:
        db.close()
