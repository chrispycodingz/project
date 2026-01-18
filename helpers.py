import requests
from flask import redirect, render_template, session
from functools import wraps
import math
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configure a robust session
session_http = requests.Session()
retries = Retry(total=5, backoff_factor=1, status_forcelist=[502, 503, 504])
session_http.mount("https://", HTTPAdapter(max_retries=retries))

API_KEY = "fd8751b3-72ec-479c-8bfc-ae65d05e2d03"
HEADERS = {
    "X-Api-Key": API_KEY,
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json"
}

def search(card_name):
    """Search for cards by name or filter with optimized data selection"""
    query = card_name.strip()
    
    # If no specific filter used, default to name search with wildcard
    if ":" not in query:
        api_query = f"name:{query}*"
    else:
        api_query = query

    # Speed Boost: We ONLY request the fields we actually show in search_results.html
    url = f"https://api.pokemontcg.io/v2/cards?q={api_query}&select=id,name,images,set"
    
    try:
        response = session_http.get(url, headers=HEADERS, timeout=30)
        if response.status_code == 200:
            return response.json().get("data", [])
        return None
    except Exception as e:
        print(f"API Search Error: {e}")
        return None

def lookup(card_id):
    """Fetch specific details for one card with optimized data selection"""
    # Use '?' for the first parameter 'select' because there is no 'q=' here
    url = f"https://api.pokemontcg.io/v2/cards/{card_id}?select=id,name,images,set,number,tcgplayer"
    
    try:
        response = session_http.get(url, headers=HEADERS, timeout=30)
        if response.status_code != 200:
            return None
            
        data = response.json().get("data")
        if not data:
            return None
        
        # Robust Price Extraction
        prices = data.get("tcgplayer", {}).get("prices", {})
        market_price = 0.0
        for p_type in ["holofoil", "unlimitedHolofoil", "normal", "reverseHolofoil", "1stEditionHolofoil"]:
            if p_type in prices:
                # Try to get market, fallback to mid, fallback to 0.0
                market_price = prices[p_type].get("market") or prices[p_type].get("mid") or 0.0
                if market_price > 0:
                    break

        return {
            "id": data.get("id"),
            "name": data.get("name"),
            "image": data.get("images", {}).get("large"),
            "price": float(market_price),
            "set": data.get("set", {}).get("name"),
            "number": data.get("number")
        }
    except Exception as e:
        print(f"API Lookup Error: {e}")
        return None

def usd(value):
    return f"${value:,.2f}"

def username_exists_in_db(db, username):
    check = db.execute("SELECT * FROM users WHERE username = ?", username)
    return True if check else False

def get_graded_multiplier(pop_count):
    """Calculates a single PSA 10 multiplier."""
    if not pop_count or int(pop_count) <= 0:
        return 1.5
    multiplier = 1 + (15 / math.log(int(pop_count) + 2))
    return round(multiplier, 2)

def get_all_graded_values(raw_price, pop_count):
    """Strict Waterfall: Ensures PSA 10 is ALWAYS the ceiling and grades never flip."""
    # 1. Calculate the absolute ceiling (PSA 10)
    p10_mult = get_graded_multiplier(pop_count)
    p10 = raw_price * p10_mult
    
    # 2. Sequential Waterfall (Each grade is a % of the grade ABOVE it)
    # This makes it mathematically impossible for a lower grade to be higher.
    p9 = p10 * 0.45
    p8 = p9 * 0.75
    p7 = p8 * 0.85
    
    # 3. The Floor-Sync: PSA 6 should be the 'Raw' value or slightly lower
    # but it MUST be lower than a PSA 7.
    p6 = min(p7 * 0.90, raw_price * 0.95)
    
    # 4. Continue the waterfall from the floor
    return {
        "PSA 10": p10,
        "PSA 9":  p9,
        "PSA 8":  p8,
        "PSA 7":  p7,
        "PSA 6":  p6,
        "PSA 5":  p6 * 0.85,
        "PSA 4":  p6 * 0.75,
        "PSA 3":  p6 * 0.65,
        "PSA 2":  p6 * 0.55,
        "PSA 1":  p6 * 0.45
    }