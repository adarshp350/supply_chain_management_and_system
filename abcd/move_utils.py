import math
import requests  # ✅ Fix typo: was `import request`

def move_towards(lat1, lng1, lat2, lng2, distance_m):
    """
    Move from (lat1, lng1) towards (lat2, lng2) by a given distance in meters.
    Returns the new latitude and longitude after moving.
    """
    if (lat1 == lat2) and (lng1 == lng2):
        return lat1, lng1

    # Convert degrees to radians
    lat1_rad = math.radians(lat1)
    lng1_rad = math.radians(lng1)
    lat2_rad = math.radians(lat2)
    lng2_rad = math.radians(lng2)

    R = 6371000  # Earth's radius in meters
    d = distance_m / R

    bearing = math.atan2(
        math.sin(lng2_rad - lng1_rad) * math.cos(lat2_rad),
        math.cos(lat1_rad) * math.sin(lat2_rad) -
        math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(lng2_rad - lng1_rad)
    )

    new_lat = math.asin(
        math.sin(lat1_rad) * math.cos(d) +
        math.cos(lat1_rad) * math.sin(d) * math.cos(bearing)
    )

    new_lng = lng1_rad + math.atan2(
        math.sin(bearing) * math.sin(d) * math.cos(lat1_rad),
        math.cos(d) - math.sin(lat1_rad) * math.sin(new_lat)
    )

    return math.degrees(new_lat), math.degrees(new_lng)


def geocode_address(address):
    try:
        response = requests.get(
            'https://nominatim.openstreetmap.org/search',
            params={'q': address, 'format': 'json', 'limit': 1},
            headers={'User-Agent': 'your-logistics-app/1.0'}
        )
        data = response.json()
        if data:
            print("📍 Geocoded:", address)
            print("➡️ Resolved as:", data[0]['display_name'])
            return float(data[0]['lat']), float(data[0]['lon'])
    except Exception as e:
        print(f"Geocoding failed: {e}")
    return 0.0, 0.0

