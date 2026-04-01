from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
import datetime

DATABASE_URL = "sqlite:///./resilio.db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    full_name = Column(String)
    employee_id = Column(String, unique=True) # IMO for Sailor, Port ID for Officer
    role = Column(String) # 'sailor' or 'port_officer'
    assigned_shipment_id = Column(Integer, ForeignKey('shipments.id'), nullable=True)

class Hub(Base):
    __tablename__ = 'hubs'
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True)
    type = Column(String)  # 'Port', 'Warehouse', 'RailYard'
    lat = Column(Float)
    lng = Column(Float)
    capacity = Column(Integer)
    current_risk = Column(Float, default=0.0) # 0.0 - 1.0

class Shipment(Base):
    __tablename__ = 'shipments'
    id = Column(Integer, primary_key=True)
    cargo_type = Column(String)
    weight = Column(Float)
    deadline = Column(DateTime)
    status = Column(String) # 'Pending', 'In Transit', 'Completed', 'Delayed', 'Awaiting Approval'
    mmsi = Column(String, nullable=True) # Maritime Mobile Service Identity
    current_lat = Column(Float, nullable=True)
    current_lng = Column(Float, nullable=True)
    current_location_id = Column(Integer, ForeignKey('hubs.id'))
    destination_id = Column(Integer, ForeignKey('hubs.id'))
    
    # New Phase 4 Fields
    mcts_suggestion = Column(String, nullable=True) # JSON string of suggested route
    approval_needed_from_id = Column(Integer, ForeignKey('hubs.id'), nullable=True)
    
    current_location = relationship("Hub", foreign_keys=[current_location_id])
    destination = relationship("Hub", foreign_keys=[destination_id])
    approval_hub = relationship("Hub", foreign_keys=[approval_needed_from_id])

class Alert(Base):
    __tablename__ = 'alerts'
    id = Column(Integer, primary_key=True)
    hub_id = Column(Integer, ForeignKey('hubs.id'))
    risk_type = Column(String) # 'Strike', 'Storm', 'Delay'
    severity = Column(Float) # 0.0 - 1.0
    message = Column(String)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    
    hub = relationship("Hub")

class Incident(Base):
    __tablename__ = 'incidents'
    id = Column(Integer, primary_key=True)
    reporter_id = Column(Integer, ForeignKey('users.id'))
    hub_id = Column(Integer, ForeignKey('hubs.id'))
    category = Column(String) # 'Extreme Weather', 'Mechanical', 'Congestion', 'Unrest'
    message = Column(String)
    severity = Column(Float)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    
    reporter = relationship("User")
    hub = relationship("Hub")

Base.metadata.create_all(bind=engine)
