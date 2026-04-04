"""
services/weather_service.py
---------------------------
Agriculture-Focused Weather Service for Tamil Nadu
================================================

This module provides weather information tailored for farmers in Tamil Nadu.
It supports:
1. Online mode fetching real-time data from OpenWeatherMap (if API key is provided).
2. Offline mode using predefined climatic profiles for Tamil Nadu regions.
3. Agricultural advice and weather alerts based on temperature, rain, and wind.
"""

import json
import logging
import datetime
import random

try:
    import requests
    _REQUESTS_AVAILABLE = True
except ImportError:
    _REQUESTS_AVAILABLE = False

logger = logging.getLogger(__name__)

# =============================================================================
# 🔑 API CONFIGURATION
# =============================================================================

# Add your OpenWeatherMap API key here.
# Get one for free at: https://openweathermap.org/api
OPENWEATHER_API_KEY = ""  # e.g., "abcdef1234567890abcdef"
OPENWEATHER_BASE_URL = "http://api.openweathermap.org/data/2.5"

# =============================================================================
# 🗺️ TAMIL NADU CLIMATE PROFILES (OFFLINE DATA)
# =============================================================================

TN_CLIMATE_PROFILES = {
    "coastal": {
        "zone_name": "Coastal Tamil Nadu",
        "districts": ["chennai", "cuddalore", "nagapattinam", "thoothukudi", "ramanathapuram", "kanyakumari"],
        "characteristics": {
            "usual_temp_range": "25°C to 35°C",
            "avg_rainfall_pattern": "Heavy rainfall during Northeast Monsoon (Oct-Dec).",
            "best_crop_season": "Samba/Thaladi seasons.",
            "monsoon_dependency": "Highly dependent on Northeast Monsoon.",
            "weather_risks": ["Cyclones", "Coastal flooding", "Salinity", "Heavy rain inundation"]
        },
        "offline_mock": {"temp_min": 26, "temp_max": 34, "humidity": 80, "wind_speed": 15, "rain_chance": 40}
    },
    "delta": {
        "zone_name": "Delta / Cauvery Basin Region",
        "districts": ["thanjavur", "tiruvarur", "trichy", "tiruchirappalli", "ariyalur", "mayiladuthurai", "tanjore"],
        "characteristics": {
            "usual_temp_range": "24°C to 38°C",
            "avg_rainfall_pattern": "Moderate to heavy rain in NE Monsoon, some SW Monsoon influence.",
            "best_crop_season": "Kuruvai, Samba, and Thaladi (Paddy focus).",
            "monsoon_dependency": "Irrigation dependent (Cauvery water) + Northeast Monsoon.",
            "weather_risks": ["Flood during heavy NE monsoon", "Water scarcity during summer", "Pest outbreaks in high humidity"]
        },
        "offline_mock": {"temp_min": 25, "temp_max": 35, "humidity": 75, "wind_speed": 10, "rain_chance": 30}
    },
    "western": {
        "zone_name": "Western Tamil Nadu",
        "districts": ["coimbatore", "erode", "tiruppur", "salem", "namakkal", "karur"],
        "characteristics": {
            "usual_temp_range": "20°C to 36°C",
            "avg_rainfall_pattern": "Benefitting from Southwest Monsoon (Jun-Sep) and some NE Monsoon.",
            "best_crop_season": "Good for millets, cotton, coconut, maize.",
            "monsoon_dependency": "Moderately dependent on both monsoons; strong reliance on groundwater/irrigation.",
            "weather_risks": ["Drought/Dry spells", "Pest attacks in dry heat", "Groundwater depletion"]
        },
        "offline_mock": {"temp_min": 22, "temp_max": 33, "humidity": 65, "wind_speed": 12, "rain_chance": 20}
    },
    "southern": {
        "zone_name": "Southern Dry Belt",
        "districts": ["madurai", "sivagangai", "virudhunagar", "theni", "dindigul", "tenkasi"],
        "characteristics": {
            "usual_temp_range": "25°C to 39°C",
            "avg_rainfall_pattern": "Lower overall rainfall, erratic distribution.",
            "best_crop_season": "Rainfed crops (millets, pulses, cotton) in Purattasi/Aipasi.",
            "monsoon_dependency": "High dependency on erratic monsoon rains and tanks (Kanmais).",
            "weather_risks": ["Heat stress", "Severe drought", "Irregular rainfall affecting sowing"]
        },
        "offline_mock": {"temp_min": 26, "temp_max": 38, "humidity": 55, "wind_speed": 8, "rain_chance": 10}
    },
    "hilly": {
        "zone_name": "Hilly / Cool Regions",
        "districts": ["nilgiris", "ooty", "kodaikanal", "yercaud", "valparai"],
        "characteristics": {
            "usual_temp_range": "10°C to 22°C",
            "avg_rainfall_pattern": "Heavy rainfall during Southwest Monsoon.",
            "best_crop_season": "Year-round for plantation crops (tea, coffee) and temperate vegetables (carrot, potato).",
            "monsoon_dependency": "Heavy reliance on SW Monsoon.",
            "weather_risks": ["Landslides", "Frost in winter (Dec-Jan)", "Heavy continuous rain washing away topsoil"]
        },
        "offline_mock": {"temp_min": 12, "temp_max": 20, "humidity": 85, "wind_speed": 5, "rain_chance": 60}
    }
}


# =============================================================================
# 1. HELPER: NORMALIZE LOCATION
# =============================================================================

def normalize_tamilnadu_location(user_input: str) -> str:
    """
    Standardises district names and checks for common alternate names/spellings.
    Returns the standardised name in lowercase.
    """
    if not user_input:
        return "unknown"
        
    text = user_input.lower().strip()
    
    aliases = {
        "trichy": "tiruchirappalli",
        "tanjore": "thanjavur",
        "ooty": "nilgiris",
        "tuticorin": "thoothukudi",
        "madras": "chennai",
        "kovai": "coimbatore",
        "nellai": "tirunelveli",
        "kanyakumari": "kanniyakumari",
        "chengalpattu": "chengalpet"
    }

    # If the user typed a full sentence, try to fish out a known city
    # Check aliases first
    for alias, standard in aliases.items():
        if alias in text:
            return standard
            
    # Check all district lists in the offline zones
    for zone in TN_CLIMATE_PROFILES.values():
        for dist in zone["districts"]:
            if dist in text:
                return dist

    # If nothing matched perfectly, assume the user provided just the city name
    return text.split()[0]


def get_tamilnadu_climate_profile(location: str) -> dict:
    """
    Returns the predefined climate profile for a Tamil Nadu agricultural region.
    Works entirely offline.
    """
    norm_loc = normalize_tamilnadu_location(location)
    
    for zone_id, zone_data in TN_CLIMATE_PROFILES.items():
        if norm_loc in zone_data["districts"]:
            return zone_data
            
    # Fallback to a generic profile if district is unknown
    return {
        "zone_name": "General Plains (Unknown District)",
        "districts": [],
        "characteristics": {
            "usual_temp_range": "24°C to 36°C",
            "avg_rainfall_pattern": "Dependent on regional monsoon trajectories.",
            "best_crop_season": "Standard Kharif and Rabi.",
            "monsoon_dependency": "Dependent on seasonal rains.",
            "weather_risks": ["Unexpected dry spells", "Pest activity"]
        },
        "offline_mock": {"temp_min": 24, "temp_max": 34, "humidity": 70, "wind_speed": 10, "rain_chance": 25}
    }


# =============================================================================
# 2. CURRENT WEATHER & FORECAST
# =============================================================================

def get_current_weather(location: str) -> dict:
    """
    Returns current weather data.
    Uses OpenWeatherMap API if a key is provided, otherwise falls back to a smart
    offline mock based on the Tamil Nadu climate profile.
    """
    norm_loc = normalize_tamilnadu_location(location)
    
    # -- Online Mode --
    if OPENWEATHER_API_KEY and _REQUESTS_AVAILABLE:
        try:
            url = f"{OPENWEATHER_BASE_URL}/weather"
            params = {
                "q": f"{norm_loc},IN",
                "appid": OPENWEATHER_API_KEY,
                "units": "metric" # gets temp in Celsius
            }
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "source": "online",
                    "location": data.get("name", location),
                    "temperature": data["main"]["temp"],
                    "feels_like": data["main"]["feels_like"],
                    "humidity": data["main"]["humidity"],
                    "wind_speed": data["wind"]["speed"] * 3.6, # Convert m/s to km/h
                    "rainfall_1h": data.get("rain", {}).get("1h", 0.0),
                    "weather_condition": data["weather"][0]["description"],
                    "timestamp": datetime.datetime.now().isoformat()
                }
        except Exception as e:
            logger.warning("Online current weather failed: %s. Using offline mode.", e)

    # -- Offline Mock Mode --
    profile = get_tamilnadu_climate_profile(location)
    mock = profile["offline_mock"]
    
    # Add a little randomness so it feels "live"
    current_temp = round(random.uniform(mock["temp_min"], mock["temp_max"]), 1)
    feels_like = current_temp + (2 if mock["humidity"] > 70 else 0)
    current_humidity = mock["humidity"] + random.randint(-5, 5)
    wind_spd = mock["wind_speed"] + random.randint(-2, 3)
    
    # Determine condition based on rain chance
    is_raining = random.randint(0, 100) < mock["rain_chance"]
    condition = "light rain" if is_raining else ("cloudy" if current_humidity > 70 else "clear skies")
    rainfall = round(random.uniform(1.0, 5.0), 1) if is_raining else 0.0

    return {
        "source": "offline_mock",
        "location": location.title(),
        "temperature": current_temp,
        "feels_like": feels_like,
        "humidity": current_humidity,
        "wind_speed": wind_spd,
        "rainfall_1h": rainfall,
        "weather_condition": condition,
        "timestamp": datetime.datetime.now().isoformat()
    }


def get_weather_forecast(location: str, days: int = 3) -> list:
    """
    Returns a short-term forecast (min/max temp, rain chance, etc).
    """
    norm_loc = normalize_tamilnadu_location(location)
    forecast_list = []
    
    # -- Online Mode --
    if OPENWEATHER_API_KEY and _REQUESTS_AVAILABLE:
        try:
            url = f"{OPENWEATHER_BASE_URL}/forecast"
            params = {
                "q": f"{norm_loc},IN",
                "appid": OPENWEATHER_API_KEY,
                "units": "metric",
                "cnt": days * 8 # API returns data in 3-hour chunks (8 per day)
            }
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                
                # Group by day
                daily_data = {}
                for item in data["list"]:
                    # Date string "YYYY-MM-DD"
                    dt_txt = item["dt_txt"].split()[0]
                    if dt_txt not in daily_data:
                        daily_data[dt_txt] = {
                            "date": dt_txt,
                            "temps": [],
                            "rain": False,
                            "humidity": [],
                            "wind": []
                        }
                    daily_data[dt_txt]["temps"].append(item["main"]["temp"])
                    daily_data[dt_txt]["humidity"].append(item["main"]["humidity"])
                    daily_data[dt_txt]["wind"].append(item["wind"]["speed"] * 3.6)
                    if "rain" in item or "shower" in item["weather"][0]["description"].lower():
                        daily_data[dt_txt]["rain"] = True

                for i, (date_str, info) in enumerate(daily_data.items()):
                    if i >= days:
                        break
                    forecast_list.append({
                        "date": date_str,
                        "min_temp": round(min(info["temps"]), 1),
                        "max_temp": round(max(info["temps"]), 1),
                        "expected_rain": info["rain"],
                        "avg_humidity": int(sum(info["humidity"]) / len(info["humidity"])),
                        "max_wind": round(max(info["wind"]), 1),
                        "summary": "Rain expected" if info["rain"] else "Mainly clear/cloudy"
                    })
                return forecast_list
        except Exception as e:
            logger.warning("Online forecast failed: %s. Using offline mode.", e)

    # -- Offline Mock Mode --
    profile = get_tamilnadu_climate_profile(location)
    mock = profile["offline_mock"]
    
    base_date = datetime.date.today()
    for i in range(days):
        f_date = base_date + datetime.timedelta(days=i+1)
        rain_trigger = random.randint(0, 100) < mock["rain_chance"]
        
        forecast_list.append({
            "date": f_date.isoformat(),
            "min_temp": mock["temp_min"] + random.randint(-2, 2),
            "max_temp": mock["temp_max"] + random.randint(-2, 2),
            "expected_rain": rain_trigger,
            "avg_humidity": mock["humidity"] + random.randint(-10, 10),
            "max_wind": mock["wind_speed"] + random.randint(0, 10),
            "summary": "Showers" if rain_trigger else "Dry daylight"
        })
        
    return forecast_list


# =============================================================================
# 3. FARMING ADVICE & ALERTS
# =============================================================================

def get_agri_weather_advice(location: str, weather_data: dict, forecast_data: list) -> list:
    """
    Generates farmer-friendly advice strings based on the current weather 
    and the regional climate profile.
    """
    advice = []
    
    temp = weather_data.get("temperature", 25)
    humidity = weather_data.get("humidity", 50)
    wind = weather_data.get("wind_speed", 5)
    is_raining_now = weather_data.get("rainfall_1h", 0) > 0 or "rain" in weather_data.get("weather_condition", "").lower()
    
    rain_expected_soon = any(f["expected_rain"] for f in forecast_data)

    # 1. Sowing & Harvest Advice
    if rain_expected_soon:
        advice.append("⚠️ Rain expected in the coming days. Delay harvesting to prevent crop damage.")
        advice.append("⏳ Good time for land preparation, but wait for rain to subside before sowing directly.")
    else:
        advice.append("✅ Dry days ahead. Good window for harvesting and drying grains.")
        
    # 2. Irrigation Advice
    if is_raining_now or rain_expected_soon:
        advice.append("💧 Pause irrigation. Natural rainfall will suffice.")
    elif temp > 35 and humidity < 60:
        advice.append("🏜️ High heat and dry conditions. Provide light evening irrigation to reduce heat stress.")
        
    # 3. Pesticide / Fertilizer Caution
    if is_raining_now or wind > 20.0:
        advice.append("🛑 Do not spray pesticides/fertilizers today! High wind or rain will wash them away.")
    elif humidity > 80:
        advice.append("🍄 High humidity detected. Check crops for fungal diseases (like blight or rust).")
        
    return advice


def get_weather_alerts(location: str, weather_data: dict, forecast_data: list) -> list:
    """
    Generates critical weather alerts (Heavy rain, Cyclone, Heatwave).
    """
    alerts = []
    
    temp = weather_data.get("temperature", 25)
    wind = weather_data.get("wind_speed", 5)
    rainfall = weather_data.get("rainfall_1h", 0)
    
    if temp >= 39:
        alerts.append("🔴 HEATWAVE ALERT: Extreme heat. Protect livestock and ensure crop hydration.")
    if rainfall > 10.0:
        alerts.append("🔴 HEAVY RAIN ALERT: Risk of field waterlogging. Ensure proper drainage.")
    if wind >= 45.0:
        alerts.append("🔴 HIGH WIND/CYCLONE CAUTION: Secure young saplings and greenhouse structures. Potential for crop lodging (falling over).")
        
    profile = get_tamilnadu_climate_profile(location)
    if "Coastal" in profile["zone_name"] and wind > 30.0:
        alerts.append("🟠 COASTAL ADVISORY: Rough winds detected. Watch out for sudden coastal squalls.")
        
    if not alerts:
        alerts.append("🟢 No severe weather alerts at this time.")
        
    return alerts


def _calculate_farming_score(weather_data: dict) -> int:
    """Bonus feature: 0 to 100 weather suitability score for general farming today."""
    score = 100
    temp = weather_data.get("temperature", 25)
    wind = weather_data.get("wind_speed", 5)
    
    # Deduct for extremes
    if temp > 36: score -= (temp - 36) * 5
    if temp < 15: score -= 10
    if wind > 20: score -= (wind - 20) * 2
    
    if "rain" in weather_data.get("weather_condition", ""):
        score -= 20 # Moderate penalty as active rain halts field work
        
    return max(0, min(100, int(score)))


# =============================================================================
# 4. WRAPPER FOR AI BRIDGE
# =============================================================================

def get_full_weather_report(location: str) -> dict:
    """
    Master function: calls all the sub-functions and returns one large
    JSON-like dict representing everything known about the location's weather.
    """
    current = get_current_weather(location)
    forecast = get_weather_forecast(location, days=3)
    profile = get_tamilnadu_climate_profile(location)
    advice = get_agri_weather_advice(location, current, forecast)
    alerts = get_weather_alerts(location, current, forecast)
    score = _calculate_farming_score(current)
    
    return {
        "location_requested": location,
        "region_profile": profile,
        "current_weather": current,
        "farming_weather_score": score,
        "forecast_3_days": forecast,
        "agri_advice": advice,
        "active_alerts": alerts
    }


def get_weather(location: str) -> str:
    """
    Backward-compatibility wrapper for ai_bridge.py
    Extracts location, gets the data, and formats it nicely in Tamil.
    """
    norm_loc = normalize_tamilnadu_location(location)
    data = get_full_weather_report(norm_loc)
    
    cur = data["current_weather"]
    region = data["region_profile"]["zone_name"]
    score = data["farming_weather_score"]
    
    response = f"🌤️ **{norm_loc.title()} (பகுதி: {region}) வானிலை அறிக்கை**\n\n"
    response += f"🌡️ தற்போதைய வெப்பநிலை: {cur['temperature']}°C (உணரும் நிலை: {cur['feels_like']}°C)\n"
    response += f"💧 ஈரப்பதம் (Humidity): {cur['humidity']}%\n"
    response += f"🌬️ বাতாடியின் வேகம் (Wind): {cur['wind_speed']} km/h\n"
    response += f"🌱 **விவசாய சாதகமான மதிப்பெண் (Farming Score):** {score}/100\n\n"
    
    response += "💡 **விவசாய ஆலோசனைகள் (Agri Advice):**\n"
    for adv in data["agri_advice"]:
        response += f"- {adv}\n"
        
    response += "\n⚠️ **எச்சரிக்கைகள் (Alerts):**\n"
    for alt in data["active_alerts"]:
        response += f"- {alt}\n"
        
    return response


# =============================================================================
# 5. DEMO EXECUTABLE
# =============================================================================

if __name__ == "__main__":
    import pprint
    
    print("=" * 60)
    print("   🌤️  TAMIL NADU AGRI-WEATHER SERVICE DEMO  🌤️")
    print("=" * 60)
    
    locations_to_test = ["Chennai", "Coimbatore", "Thanjavur", "Madurai", "Nilgiris"]
    
    for loc in locations_to_test:
        print(f"\n[{loc.upper()}] Fetching weather report...")
        report = get_full_weather_report(loc)
        
        # We print a structured summary rather than the huge raw dict
        print(f"  Region Zone : {report['region_profile']['zone_name']}")
        print(f"  Condition   : {report['current_weather']['temperature']}°C, {report['current_weather']['weather_condition']}")
        print(f"  Farming Src : {report['farming_weather_score']} / 100")
        print(f"  Alerts      : {report['active_alerts'][0]}")
        
    print("\n" + "-"*60)
    print("Full JSON-like structure example for 'Trichy':")
    pprint.pprint(get_full_weather_report("Trichy"))
    print("-" * 60)
