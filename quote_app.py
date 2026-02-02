import os
import json
import requests
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

# --- CONFIGURATION ---
GOLD_API_KEY = "goldapi-3dyvs19mkx6hjzq-io" 

# --- STYLES LIST ---
STYLES = [
    "Bracelet", "Earring", "Eternity Band", "Hoops", 
    "Men's Ring", "Necklace", "Pendant", "Fancy Ring", "Solitaire Ring"
]

def get_live_gold_price():
    try:
        url = "https://www.goldapi.io/api/XAU/USD"
        headers = {"x-access-token": GOLD_API_KEY, "Content-Type": "application/json"}
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code == 200:
            return float(response.json().get('price'))
        return 2750.00 
    except:
        return 2750.00 

def calculate_quote(data):
    SPOT_GOLD = get_live_gold_price()
    
    # 1. GET WEIGHT (MANDATORY)
    try:
        weight = float(data.get('weight_g', 0))
    except:
        weight = 0.0
    
    # 2. GOLD COST
    purity_val = 0.750 if "18" in data.get('purity', '14') else 0.585
    price_per_gram = (SPOT_GOLD / 31.1035) * purity_val
    gold_cost = (weight * price_per_gram) * 1.10 # 10% Gold Loss

    # 3. DIAMOND COST
    ctw = float(data.get('ctw') or 0)
    diamond_cost = ctw * 110.00

    # 4. LABOR (SETTING)
    try:
        stone_count = int(data.get('stone_count', 0))
    except:
        stone_count = 0
        
    if stone_count > 0 and ctw > 0:
        avg_size = ctw / stone_count
        if avg_size <= 0.20: rate = 1.00
        elif avg_size <= 0.50: rate = 2.00
        elif avg_size <= 1.50: rate = 4.00
        else: rate = 9.00
        setting_cost = stone_count * rate
    else:
        setting_cost = 0.00

    # 5. LABOR (CASTING & BASE FEES)
    sl = str(data.get('style', '')).lower()
    casting_base = 4.00
    
    if "necklace" in sl:
        fixed_add = 250.00
    elif "bracelet" in sl:
        fixed_add = 150.00
    elif any(x in sl for x in ['chain', 'miami', 'rope']):
        fixed_add = 30.00
    else:
        fixed_add = 6.50
        
    casting_cost = casting_base + fixed_add
        
    # --- PROFIT MARGIN APPLICATION (1.35x) ---
    labor_cost_total = setting_cost + casting_cost
    
    # Apply 35% Markup to EACH component for the retail breakdown
    gold_retail = gold_cost * 1.30
    diamond_retail = diamond_cost * 1.30
    labor_retail = labor_cost_total * 1.30
    
    # Total Price
    final_price = gold_retail + diamond_retail + labor_retail

    return {
        "price": round(final_price, 2),
        "breakdown": {
            "gold": round(gold_retail, 2),       
            "diamond": round(diamond_retail, 2), 
            "labor": round(labor_retail, 2),     
            "spot": SPOT_GOLD,
            "weight": weight
        }
    }

@app.route('/')
def home():
    return render_template('quote_form.html', styles=sorted(STYLES))

@app.route('/calculate', methods=['POST'])
def calculate():
    data = request.json
    quote = calculate_quote(data)
    return jsonify(quote)

if __name__ == '__main__':
    app.run(debug=True, port=5002)