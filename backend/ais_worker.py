import asyncio
import json
import websockets
from .models import Shipment, SessionLocal

# Global Config
AIS_CONFIG = {
    "api_key": None,
    "active": False
}

# Singapore / SE Asia Bounding Box: [ [lat, lon], [lat, lon] ]
# Defined as [ [minLat, minLon], [maxLat, maxLon] ]
SEA_BOUNDING_BOX = [[[1.0, 100.0], [5.0, 105.0]]]

async def stream_ais_data():
    """
    Connects to aisstream.io and updates shipment coordinates in the DB.
    """
    print("AISStream Worker Initialized.")
    
    while True:
        if not AIS_CONFIG["api_key"]:
            # Wait for user to provide API Key via /config/api_key
            await asyncio.sleep(5)
            continue
            
        uri = "wss://stream.aisstream.io/v0/stream"
        
        try:
            async with websockets.connect(uri) as websocket:
                subscribe_msg = {
                    "APIKey": AIS_CONFIG["api_key"],
                    "BoundingBoxes": SEA_BOUNDING_BOX,
                    "FilterMessageTypes": ["PositionReport"]
                }
                
                await websocket.send(json.dumps(subscribe_msg))
                print(f"AISStream: Subscribed to bounding box {SEA_BOUNDING_BOX}")
                AIS_CONFIG["active"] = True
                
                async for message in websocket:
                    data = json.loads(message)
                    
                    # Update local DB with new coordinates
                    if "MetaData" in data:
                        metadata = data["MetaData"]
                        mmsi = str(metadata.get("MMSI"))
                        
                        # Only process Position Reports
                        msg_type = data.get("MessageType")
                        if msg_type == "PositionReport":
                            report = data["Message"]["PositionReport"]
                            lat = report.get("Latitude")
                            lon = report.get("Longitude")
                            
                            if lat and lon:
                                update_shipment_in_db(mmsi, lat, lon)
                                
        except Exception as e:
            print(f"AISStream Error: {e}. Retrying in 10s...")
            AIS_CONFIG["active"] = False
            await asyncio.sleep(10)

def update_shipment_in_db(mmsi, lat, lon):
    """
    Updates the 'current_lat' and 'current_lng' for a shipment matching the MMSI.
    """
    db = SessionLocal()
    try:
        shipment = db.query(Shipment).filter(Shipment.mmsi == mmsi).first()
        if shipment:
            shipment.current_lat = lat
            shipment.current_lng = lon
            shipment.status = "In Transit (LIVE)"
            db.commit()
            # print(f"LIVE UPDATE: Shipment {shipment.id} (MMSI {mmsi}) relocated to {lat}, {lon}")
    except Exception as e:
        print(f"DB Update Error (AIS): {e}")
    finally:
        db.close()
