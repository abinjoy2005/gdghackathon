from models import Hub, Shipment, Base, SessionLocal, engine, User
import datetime

def seed():
    db = SessionLocal()
    # Ensure tables are created
    Base.metadata.drop_all(bind=engine) # Wipe old schema
    Base.metadata.create_all(bind=engine)
    
    # 1. Add Hubs (Global Top Ports)
    hubs = [
        # East Asia Cluster
        Hub(id=1, name="Shanghai Port", type="Port", lat=31.22, lng=121.48, capacity=50000),
        Hub(id=2, name="Singapore Port", type="Port", lat=1.26, lng=103.84, capacity=37000),
        Hub(id=3, name="Ningbo-Zhoushan Port", type="Port", lat=29.86, lng=121.54, capacity=28000),
        Hub(id=4, name="Shenzhen Port", type="Port", lat=22.54, lng=114.05, capacity=27000),
        Hub(id=5, name="Busan Port", type="Port", lat=35.10, lng=129.04, capacity=21000),
        Hub(id=6, name="Qingdao Port", type="Port", lat=36.06, lng=120.38, capacity=21000),
        Hub(id=7, name="Hong Kong Port", type="Port", lat=22.33, lng=114.18, capacity=19000),
        
        # Southeast Asia Cluster
        Hub(id=8, name="Port Klang", type="Port", lat=3.13, lng=101.68, capacity=13000),
        Hub(id=9, name="Tanjung Pelepas", type="Port", lat=1.35, lng=103.54, capacity=10000),
        Hub(id=10, name="Laem Chabang", type="Port", lat=13.08, lng=100.91, capacity=8000),
        
        # Europe Cluster
        Hub(id=11, name="Rotterdam Port", type="Port", lat=51.92, lng=4.47, capacity=14000),
        Hub(id=12, name="Antwerp Port", type="Port", lat=51.21, lng=4.40, capacity=12000),
        Hub(id=13, name="Hamburg Port", type="Port", lat=53.55, lng=9.99, capacity=8000),
        
        # Middle East / India Cluster
        Hub(id=14, name="Jebel Ali (Dubai)", type="Port", lat=25.01, lng=55.06, capacity=14000),
        Hub(id=15, name="Mundra Port", type="Port", lat=22.84, lng=69.72, capacity=5000),
        Hub(id=16, name="Colombo Port", type="Port", lat=6.92, lng=79.86, capacity=7000),
        
        # Americas Cluster
        Hub(id=17, name="Los Angeles Port", type="Port", lat=33.74, lng=-118.26, capacity=9000),
        Hub(id=18, name="Long Beach Port", type="Port", lat=33.77, lng=-118.19, capacity=8000),
        Hub(id=19, name="New York/NJ Port", type="Port", lat=40.71, lng=-74.00, capacity=7000),
        Hub(id=20, name="Santos Port", type="Port", lat=-23.95, lng=-46.33, capacity=4000),
    ]
    
    for h in hubs:
        db.add(h)
    db.commit()
    
    # 2. Add Shipments
    shipments = [
        Shipment(id=1, cargo_type="Electronics", weight=1200.5, deadline=datetime.datetime.now() + datetime.timedelta(days=5), 
                 status="In Transit", mmsi="353136000", current_location_id=1, destination_id=4),
        Shipment(id=2, cargo_type="Apparel", weight=450.0, deadline=datetime.datetime.now() + datetime.timedelta(days=7), 
                 status="Pending", mmsi="219403000", current_location_id=1, destination_id=5),
        Shipment(id=3, cargo_type="Medical Supplies", weight=300.2, deadline=datetime.datetime.now() + datetime.timedelta(days=3), 
                 status="In Transit", mmsi="248911000", current_location_id=2, destination_id=4)
    ]
    
    for s in shipments:
        db.add(s)
    db.commit()

    # 3. Add Pre-registered Demo Users
    users = [
        User(id=1, email="sailor@resilio.com", hashed_password="pass", full_name="Jack Sparrow", employee_id="IMO12345", role="sailor", assigned_shipment_id=1),
        User(id=2, email="officer@resilio.com", hashed_password="pass", full_name="Port Authority", employee_id="PORT001", role="port_officer")
    ]
    for u in users:
        db.add(u)
    db.commit()

    print("Database Seeded Successfully with Phase 4 Archetypes.")

if __name__ == "__main__":
    seed()
