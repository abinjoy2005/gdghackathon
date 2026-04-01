import math

def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    R = 6371 # Earth radius in km
    dLat = math.radians(lat2 - lat1)
    dLon = math.radians(lon2 - lon1)
    a = math.sin(dLat / 2) * math.sin(dLat / 2) + \
        math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * \
        math.sin(dLon / 2) * math.sin(dLon / 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def generate_global_routes(hubs):
    """
    hubs: List of Hub objects from SQLAlchemy
    Returns: dict of (start_id, end_id) -> travel_time_hours
    """
    routes = {}
    
    # 1. Global Transshipment Hub IDs (The "Super-Nodes")
    # 1: Shanghai, 2: Singapore, 11: Rotterdam, 14: Jebel Ali, 17: LA
    SUPER_NODES = [1, 2, 11, 14, 17]
    
    # 2. Regional Connectivity: Connect every hub to its 4 nearest neighbors
    for h1 in hubs:
        distances = []
        for h2 in hubs:
            if h1.id == h2.id: continue
            dist = haversine(h1.lat, h1.lng, h2.lat, h2.lng)
            distances.append((h2.id, dist))
        
        # Sort by distance
        distances.sort(key=lambda x: x[1])
        
        # Connect to 4 nearest
        for target_id, dist in distances[:4]:
            # Average shipping speed approx 20 knots (~37 km/h)
            travel_time = max(4, round(dist / 37)) 
            routes[(h1.id, target_id)] = travel_time
            
    # 3. Global Arteries: Connect all Super-Nodes to each other
    for i in range(len(SUPER_NODES)):
        for j in range(i + 1, len(SUPER_NODES)):
            try:
                sid = SUPER_NODES[i]
                tid = SUPER_NODES[j]
                
                h1 = next(h for h in hubs if h.id == sid)
                h2 = next(h for h in hubs if h.id == tid)
                
                dist = haversine(h1.lat, h1.lng, h2.lat, h2.lng)
                travel_time = max(24, round(dist / 37))
                
                routes[(sid, tid)] = travel_time
                routes[(tid, sid)] = travel_time
            except StopIteration:
                continue # Hub might not be in the current seed
                
    return routes
