import os
import json
import random
from datetime import datetime, timedelta
from flask import Flask
from backend.database import db, init_db
from backend.models import Product, Review, SalesHistory
from backend.ml_engine import MLEngine

# Sample customer reviews with known/intended sentiment profiles
SAMPLE_REVIEWS = {
    'smartphone': [
        "This is an absolute masterpiece! The display is gorgeous, and the performance is incredibly fast. I've never seen such good battery life on a phone. The camera is outstanding, especially in low light. Highly recommended!",
        "Very solid phone. It feels premium and runs smoothly. The screen is clear and responsive. Battery life is decent, though it drains a bit fast when playing intensive games. A bit expensive but worth it.",
        "Disappointed with the purchase. The phone runs extremely slow and lags during normal use. The battery drains too fast, lasting only half a day. Charging is also sluggish. Not worth this premium price.",
        "It's a decent product for the price. Not the best camera, but general performance is fine. Battery life is average. I guess it's a solid mid-range choice, but nothing extraordinary.",
        "Terrible experience. The screen cracked easily on a small drop. The interface is laggy, and many apps keep crashing. The customer support was useless when I called. I'm returning it.",
        "Exceptional value for money. Love the performance and smooth 120Hz refresh rate. Sound is crisp, and charging is incredibly fast. Spigen case fits perfectly on it. Extremely happy!"
    ],
    'headphone': [
        "The sound quality is incredible! Clear highs, deep rich bass, and the active noise cancelling (ANC) is outstanding. Extremely comfortable to wear for long listening sessions. Battery life is superb.",
        "Good headphones. The sound is balanced and crisp. ANC works well to block out office noise. The earcups can get a bit warm after an hour of use, but overall I'm satisfied with the product.",
        "Horrible sound. The bass is muddy and the highs are muffled. The bluetooth connection keeps dropping every few minutes. The plastic build feels cheap and fragile. Avoid this waste of money.",
        "Average headphones. Sound is okay, ANC is weak. They work, but you can find better value elsewhere. Battery is durable enough for daily commutes.",
        "I hate the touch controls. They are very annoying and register accidental taps. Sound is decent, but the headband hurts my head. I'm disappointed and planning to return them.",
        "Amazing headphones! The active noise cancellation is pure magic. Battery life lasts for days on a single charge. Super comfortable and premium build."
    ],
    'smartwatch': [
        "Excellent smartwatch! The fitness tracking is incredibly accurate, and the GPS works perfectly. AMOLED screen is bright and beautiful even under direct sunlight. Battery life is impressive.",
        "Great health companion. Sleep tracking and heart rate monitor work well. The notifications are fast and smooth. It needs charging every day, which is a bit annoying, but overall very happy.",
        "Absolute waste of money. The step tracker is inaccurate, sometimes counting steps while I am driving. The screen is laggy and unresponsive. The app keeps crashing. Very bad.",
        "It is okay. A basic smartwatch that shows notifications. Nothing fancy. The battery lasts about 2 days. The heart rate sensor is sometimes slow.",
        "Very disappointed. The screen got scratched on the first day. The battery drains within 8 hours. The pedometer is defective. Terrible product.",
        "Super design and durable case. The fitness coaching features are amazing. Love the battery life which lasts for a full week. Best smartwatch on the market!"
    ],
    'charger': [
        "Incredibly fast charger! It charges my laptop and phone simultaneously without getting too hot. The GaN tech makes it compact and perfect for travel. Outstanding value.",
        "Decent charger. Multiple ports are handy. Charges at advertised speeds. It is a bit heavy, but it feels solid and reliable.",
        "Defective product. It stopped working after just two weeks. It gets extremely hot when charging one device. A potential fire hazard. Do not buy!",
        "Average charger. It is quite large and covers adjacent outlets. Charges fine, but nothing special.",
        "Disappointed. The USB-C ports are loose, and cables keep unplugging. The charging speed drops drastically when using multiple ports. Bad quality."
    ],
    'accessory': [
        "Super durable case! I've dropped my phone multiple times and it protected it perfectly. High-quality TPU material that feels solid in hand.",
        "Decent case. Fits well and has a nice texture. Provides average protection. The buttons are slightly hard to press, but it's okay for the price.",
        "Waste of money. The plastic discolored within a month, turning an ugly yellow. It feels cheap and slippery, and doesn't offer drop protection.",
        "Very solid power bank. Holds a lot of charge (20000mAh) and charging is fast. A bit heavy to carry around, but very durable and reliable."
    ]
}

NAMES = ["Aarav", "Priya", "Rahul", "Anjali", "Vikram", "Sneha", "Rohan", "Neha", "Amit", "Kiran"]

def get_sentiment_reviews(category, count=8):
    cat_key = category.lower()
    if cat_key not in SAMPLE_REVIEWS:
        cat_key = 'accessory'
    
    reviews_pool = SAMPLE_REVIEWS[cat_key]
    selected_reviews = []
    
    # We want a mix of sentiments
    engine = MLEngine()
    
    for _ in range(count):
        text = random.choice(reviews_pool)
        reviewer = random.choice(NAMES) + " " + random.choice(["Sharma", "Verma", "Kumar", "Patel", "Singh", "Gupta"])
        
        # Add random variations so reviews aren't exactly duplicates
        variations = [
            "", " Fits my needs perfectly.", " Overall, quite pleased.", 
            " Would buy again.", " Honestly, skip this one.", " Very fast delivery too."
        ]
        text_with_variation = text + random.choice(variations)
        
        score, label = engine.analyze_sentiment(text_with_variation)
        
        selected_reviews.append({
            'reviewer_name': reviewer,
            'review_text': text_with_variation,
            'sentiment_score': score,
            'sentiment_label': label,
            'date': datetime.now() - timedelta(days=random.randint(1, 180))
        })
        
    return selected_reviews

def generate_sales_history(base_units, trend_type):
    """
    Generates 24 months of sales history.
    trend_type: 'growing', 'declining', 'cyclical', 'stable'
    """
    history = []
    # Let's start 24 months ago: 2024-07 up to 2026-06
    start_date = datetime(2024, 7, 1)
    
    for month_idx in range(24):
        current_date = start_date + timedelta(days=month_idx * 30.5)
        month_str = current_date.strftime('%Y-%m')
        
        # Trend factor
        if trend_type == 'growing':
            # Grow by 2% to 4% each month with some noise
            factor = 1.0 + (month_idx * 0.04) + random.uniform(-0.1, 0.1)
        elif trend_type == 'declining':
            # Decline by 2% to 3% each month
            factor = max(0.1, 1.0 - (month_idx * 0.03) + random.uniform(-0.08, 0.08))
        elif trend_type == 'cyclical':
            # Seasonal variation (peaks around month 5, 12, 17, 24 - representing holiday sales)
            sine_wave = math_factor = 0.2 * random.choice([0.8, 1.2]) + 0.3 * (1.0 + (month_idx % 12 == 5 or month_idx % 12 == 11))
            factor = 0.9 + sine_wave + random.uniform(-0.08, 0.08)
        else: # stable
            factor = 1.0 + random.uniform(-0.12, 0.12)
            
        units = int(round(base_units * factor))
        # Ensure units > 0
        units = max(5, units)
        
        # Average revenue calculation
        revenue = units * base_units * 0.8 # just a mock revenue scaling
        history.append({
            'month': month_str,
            'units_sold': units,
            'revenue': round(revenue, 2)
        })
        
    return history

def seed_database():
    print("Initializing Database seeding...")
    
    # Products catalog data
    products_data = [
        # Smartphones
        {
            'name': 'Galaxy S24 Ultra',
            'brand': 'Samsung',
            'category': 'smartphone',
            'price': 1199.99,
            'specs': {
                'RAM': '12GB',
                'Storage': '256GB',
                'Processor': 'Snapdragon 8 Gen 3',
                'Camera': '200MP Quad Camera',
                'Display': '6.8" Dynamic AMOLED 2X',
                'Water Resistance': 'IP68'
            },
            'battery_life_hours': 22.5,
            'performance_score': 98,
            'rating': 4.8,
            'trend_type': 'growing',
            'base_units': 150
        },
        {
            'name': 'iPhone 15 Pro',
            'brand': 'Apple',
            'category': 'smartphone',
            'price': 999.99,
            'specs': {
                'RAM': '8GB',
                'Storage': '128GB',
                'Processor': 'A17 Pro',
                'Camera': '48MP Triple Camera',
                'Display': '6.1" Super Retina XDR',
                'Body': 'Titanium Design'
            },
            'battery_life_hours': 20.0,
            'performance_score': 96,
            'rating': 4.7,
            'trend_type': 'growing',
            'base_units': 180
        },
        {
            'name': 'Pixel 8 Pro',
            'brand': 'Google',
            'category': 'smartphone',
            'price': 899.99,
            'specs': {
                'RAM': '12GB',
                'Storage': '128GB',
                'Processor': 'Google Tensor G3',
                'Camera': '50MP Triple Camera',
                'Display': '6.7" Super Actua Display',
                'AI Features': 'Magic Eraser, Best Take'
            },
            'battery_life_hours': 19.0,
            'performance_score': 90,
            'rating': 4.5,
            'trend_type': 'stable',
            'base_units': 110
        },
        {
            'name': 'OnePlus 12',
            'brand': 'OnePlus',
            'category': 'smartphone',
            'price': 799.99,
            'specs': {
                'RAM': '16GB',
                'Storage': '256GB',
                'Processor': 'Snapdragon 8 Gen 3',
                'Camera': '50MP Hasselblad Camera',
                'Display': '6.82" 2K AMOLED',
                'Charging': '100W SUPERVOOC Fast Charge'
            },
            'battery_life_hours': 24.0,
            'performance_score': 94,
            'rating': 4.6,
            'trend_type': 'growing',
            'base_units': 90
        },
        {
            'name': 'Galaxy A54 5G',
            'brand': 'Samsung',
            'category': 'smartphone',
            'price': 349.99,
            'specs': {
                'RAM': '6GB',
                'Storage': '128GB',
                'Processor': 'Exynos 1380',
                'Camera': '50MP Triple Camera',
                'Display': '6.4" Super AMOLED',
                'Water Resistance': 'IP67'
            },
            'battery_life_hours': 18.0,
            'performance_score': 74,
            'rating': 4.2,
            'trend_type': 'declining', # phasing out for newer models
            'base_units': 140
        },
        # Bluetooth Headphones
        {
            'name': 'WH-1000XM5',
            'brand': 'Sony',
            'category': 'headphone',
            'price': 348.00,
            'specs': {
                'Type': 'Over-Ear',
                'Noise Cancelling': 'Industry Leading ANC',
                'Driver': '30mm',
                'Microphones': '8 Mics for clear calls',
                'Bluetooth': 'v5.2'
            },
            'battery_life_hours': 30.0,
            'performance_score': 92,
            'rating': 4.7,
            'trend_type': 'stable',
            'base_units': 120
        },
        {
            'name': 'QuietComfort Ultra',
            'brand': 'Bose',
            'category': 'headphone',
            'price': 429.00,
            'specs': {
                'Type': 'Over-Ear',
                'Noise Cancelling': 'Customizable ANC',
                'Spatial Audio': 'Immersive Audio mode',
                'Controls': 'Customizable touch strip'
            },
            'battery_life_hours': 24.0,
            'performance_score': 93,
            'rating': 4.6,
            'trend_type': 'growing',
            'base_units': 80
        },
        {
            'name': 'AirPods Pro 2',
            'brand': 'Apple',
            'category': 'headphone',
            'price': 249.00,
            'specs': {
                'Type': 'In-Ear TWS',
                'Noise Cancelling': 'Active ANC & Transparency',
                'Chip': 'Apple H2 Chip',
                'Case': 'MagSafe Charging Case (USB-C)'
            },
            'battery_life_hours': 30.0, # Including case
            'performance_score': 89,
            'rating': 4.7,
            'trend_type': 'growing',
            'base_units': 200
        },
        # Smart Watches
        {
            'name': 'Watch Series 9',
            'brand': 'Apple',
            'category': 'smartwatch',
            'price': 399.00,
            'specs': {
                'Display': 'Always-On Retina OLED',
                'Sensor': 'ECG, Blood Oxygen, Temp',
                'Processor': 'S9 SiP with Double Tap gesture',
                'GPS': 'Built-in GPS'
            },
            'battery_life_hours': 18.0,
            'performance_score': 88,
            'rating': 4.5,
            'trend_type': 'stable',
            'base_units': 130
        },
        {
            'name': 'Venu 3',
            'brand': 'Garmin',
            'category': 'smartwatch',
            'price': 449.99,
            'specs': {
                'Display': '1.4" AMOLED Screen',
                'GPS': 'Multi-GNSS GPS system',
                'Fitness Features': 'Wheelchair mode, Body Battery',
                'Calling': 'On-wrist calls and voice assistant'
            },
            'battery_life_hours': 336.0, # 14 days!
            'performance_score': 86,
            'rating': 4.6,
            'trend_type': 'growing',
            'base_units': 60
        },
        {
            'name': 'Galaxy Watch 6',
            'brand': 'Samsung',
            'category': 'smartwatch',
            'price': 299.00,
            'specs': {
                'Display': 'Super AMOLED Screen',
                'OS': 'Wear OS Powered by Samsung',
                'Sensor': 'BioActive Sensor (HR, ECG, BIA)',
                'Sleep Tracking': 'Advanced Sleep Coaching'
            },
            'battery_life_hours': 40.0,
            'performance_score': 85,
            'rating': 4.3,
            'trend_type': 'stable',
            'base_units': 100
        },
        # Chargers
        {
            'name': 'Prime 100W GaN Wall Charger',
            'brand': 'Anker',
            'category': 'charger',
            'price': 84.99,
            'specs': {
                'Technology': 'GaN (Gallium Nitride) Prime',
                'Ports': '3 Ports (2 USB-C, 1 USB-A)',
                'Max Output': '100W Single Port',
                'Safety': 'ActiveShield 2.0 temperature monitoring'
            },
            'battery_life_hours': None,
            'performance_score': 82,
            'rating': 4.8,
            'trend_type': 'growing',
            'base_units': 250
        },
        {
            'name': 'BoostCharge Pro 3-in-1 Wireless Charger',
            'brand': 'Belkin',
            'category': 'charger',
            'price': 149.99,
            'specs': {
                'Output': '15W Fast Wireless Charging',
                'Compatiblity': 'Apple iPhone, Apple Watch, AirPods',
                'Standard': 'Qi2 Certified'
            },
            'battery_life_hours': None,
            'performance_score': 80,
            'rating': 4.4,
            'trend_type': 'stable',
            'base_units': 80
        },
        # Accessories
        {
            'name': 'Tough Armor Case',
            'brand': 'Spigen',
            'category': 'accessory',
            'price': 29.99,
            'specs': {
                'Material': 'TPU and Polycarbonate Dual Layer',
                'Protection': 'Military Grade Drop protection (MIL-STD 810G)',
                'Stand': 'Built-in kickstand'
            },
            'battery_life_hours': None,
            'performance_score': 75,
            'rating': 4.6,
            'trend_type': 'stable',
            'base_units': 300
        },
        {
            'name': '325 Power Bank 20K',
            'brand': 'Anker',
            'category': 'accessory',
            'price': 42.99,
            'specs': {
                'Capacity': '20000mAh / 74Wh',
                'Output Ports': '1 USB-C, 1 USB-A',
                'Charging Tech': 'PowerIQ charging technology'
            },
            'battery_life_hours': 48.0, # Estimated recharge backup usage hours
            'performance_score': 80,
            'rating': 4.5,
            'trend_type': 'stable',
            'base_units': 220
        }
    ]
    
    # Empty existing db
    db.drop_all()
    db.create_all()
    
    # Populate products
    for p_info in products_data:
        p = Product(
            name=p_info['name'],
            brand=p_info['brand'],
            category=p_info['category'],
            price=p_info['price'],
            battery_life_hours=p_info['battery_life_hours'],
            performance_score=p_info['performance_score'],
            rating=p_info['rating']
        )
        p.set_specs(p_info['specs'])
        
        db.session.add(p)
        db.session.flush() # Flush to get product ID
        
        # Populate Reviews
        reviews = get_sentiment_reviews(p.category, count=random.randint(6, 10))
        for r_info in reviews:
            r = Review(
                product_id=p.id,
                reviewer_name=r_info['reviewer_name'],
                review_text=r_info['review_text'],
                sentiment_score=r_info['sentiment_score'],
                sentiment_label=r_info['sentiment_label'],
                date=r_info['date']
            )
            db.session.add(r)
            
        # Update product average rating based on seeded reviews to be authentic
        all_sentiment_ratings = [
            5.0 if rev['sentiment_label'] == 'positive' else 
            (3.0 if rev['sentiment_label'] == 'neutral' else 2.0)
            for rev in reviews
        ]
        avg_rating = round(sum(all_sentiment_ratings) / len(all_sentiment_ratings), 1)
        # Apply small adjustment to match baseline rating
        p.rating = round(0.4 * p_info['rating'] + 0.6 * avg_rating, 1)
        
        # Populate Sales History (24 months)
        sales = generate_sales_history(p_info['base_units'], p_info['trend_type'])
        for s_info in sales:
            sh = SalesHistory(
                product_id=p.id,
                month=s_info['month'],
                units_sold=s_info['units_sold'],
                revenue=s_info['revenue']
            )
            db.session.add(sh)
            
    db.session.commit()
    print("Database seeding completed successfully!")

if __name__ == '__main__':
    # Setup temporary Flask context to seed
    app = Flask(__name__)
    init_db(app)
    with app.app_context():
        seed_database()
