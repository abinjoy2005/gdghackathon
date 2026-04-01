import random
import datetime

class IngestionLayer:
    def __init__(self):
        self.weather_conditions = ["Clear", "Storm", "Hurricane", "Fog"]
        self.news_keywords = ["Strike", "Labor Dispute", "Port Delay", "Global Supply Chain Crisis"]

    def get_weather_risk(self, hub_name):
        condition = random.choice(self.weather_conditions)
        risk = 0.0
        if condition == "Storm": risk = 0.5
        elif condition == "Hurricane": risk = 1.0
        elif condition == "Fog": risk = 0.3
        return {"hub": hub_name, "condition": condition, "risk": risk}

    def get_news_alert(self):
        if random.random() > 0.8: # 20% chance of alert
            keyword = random.choice(self.news_keywords)
            return {
                "type": "Strike" if "Strike" in keyword or "Dispute" in keyword else "Delay", 
                "severity": random.uniform(0.7, 1.0), 
                "message": f"News: {keyword} detected at global hub."
            }
        return None

    def get_iot_pings(self, truck_id, current_lat, current_lng):
        return {
            "truck_id": truck_id,
            "lat": current_lat + random.uniform(-0.01, 0.01),
            "lng": current_lng + random.uniform(-0.01, 0.01),
            "timestamp": datetime.datetime.utcnow().isoformat()
        }
