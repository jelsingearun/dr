import requests
from src.utils.logger import get_logger

logger = get_logger()

class PoliceFinder:
    """
    Utility to find the nearest police station relative to a given geolocation
    using the open-source Overpass API (OpenStreetMap).
    """
    def __init__(self, api_url=None, radius=None):
        import os
        self.api_url = api_url or os.getenv("OVERPASS_API_URL", "https://overpass-api.de/api/interpreter")
        self.radius = radius or int(os.getenv("POLICE_SEARCH_RADIUS", 5000))

    def find_nearest(self, lat: float, lng: float):
        """
        Search for amenity=police within the search radius of the coordinates.
        Returns a dict with station info or None if not found.
        """
        query = f"""
        [out:json][timeout:25];
        (
          node["amenity"="police"](around:{self.radius},{lat},{lng});
          way["amenity"="police"](around:{self.radius},{lat},{lng});
          relation["amenity"="police"](around:{self.radius},{lat},{lng});
        );
        out center;
        """
        
        try:
            logger.info(f"🔍 Searching for nearby police stations within {self.radius}m of {lat}, {lng}...")
            response = requests.post(self.api_url, data={"data": query}, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            elements = data.get("elements", [])
            if not elements:
                logger.warning("📍 No police stations found in the immediate vicinity.")
                return None
            
            # Find the closest one based on lat/lng distance (simplified)
            # Elements have 'lat', 'lon' or 'center' (for ways/relations)
            stations = []
            for el in elements:
                s_lat = el.get("lat") or el.get("center", {}).get("lat")
                s_lon = el.get("lon") or el.get("center", {}).get("lon")
                name = el.get("tags", {}).get("name", "Unknown Police Station")
                if s_lat and s_lon:
                    dist = ((s_lat - lat)**2 + (s_lon - lng)**2)**0.5
                    stations.append({
                        "name": name,
                        "lat": s_lat,
                        "lng": s_lon,
                        "distance_raw": dist
                    })
            
            if not stations:
                return None
                
            nearest = min(stations, key=lambda x: x["distance_raw"])
            logger.info(f"✅ Found nearest station: {nearest['name']}")
            return nearest

        except Exception as e:
            logger.error(f"❌ Error querying Overpass API: {e}")
            return None
