import os
from supabase import create_client, Client
from dotenv import load_dotenv
import random
import uuid

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY")

if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
    print("Warning: SUPABASE_URL or SUPABASE_SERVICE_KEY not set. Using mock data generation only.")

# Initialize Supabase client
supabase: Client = None
if SUPABASE_URL and SUPABASE_SERVICE_KEY:
    supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

# Mock Platforms
PLATFORMS = [
    {"name": "Blinkit", "slug": "blinkit", "logo_url": "/blinkit.png", "base_url": "https://blinkit.com"},
    {"name": "Zepto", "slug": "zepto", "logo_url": "/zepto.png", "base_url": "https://zeptonow.com"},
    {"name": "Swiggy Instamart", "slug": "swiggy", "logo_url": "/swiggy.png", "base_url": "https://swiggy.com/instamart"},
    {"name": "BigBasket", "slug": "bigbasket", "logo_url": "/bigbasket.png", "base_url": "https://bigbasket.com"},
]

# Mock Categories and Products
CATEGORIES = {
    "Dairy": [
        ("Amul Toned Milk", "1L", 54),
        ("Farm Fresh Eggs", "6 pcs", 60),
        ("Amul Butter", "100g", 56),
        ("Britannia Cheese Slices", "200g", 125),
        ("Epigamia Greek Yogurt", "90g", 45),
        ("Mother Dairy Paneer", "200g", 85),
        ("Nestle Everyday Dairy Whitener", "400g", 210),
        ("Yakult Probiotic Drink", "5x65ml", 80),
    ],
    "Staples": [
        ("Aashirvaad Atta", "5kg", 240),
        ("India Gate Basmati Rice", "1kg", 185),
        ("Tata Salt", "1kg", 25),
        ("Fortune Sunflower Oil", "1L", 145),
        ("Tata Sampann Toor Dal", "1kg", 180),
        ("Madhur Sugar", "1kg", 55),
        ("Everest Garam Masala", "100g", 85),
        ("Catch Turmeric Powder", "200g", 65),
    ],
    "Beverages": [
        ("Coca Cola", "1.25L", 65),
        ("Taj Mahal Tea", "500g", 360),
        ("Nescafe Classic Coffee", "100g", 320),
        ("Tropicana Mixed Fruit Juice", "1L", 115),
        ("Red Bull Energy Drink", "250ml", 125),
        ("Kinley Water", "1L", 20),
        ("Frooti Mango Drink", "1.2L", 70),
        ("Bournvita Health Drink", "500g", 235),
    ],
    "Snacks": [
        ("Lays Magic Masala", "50g", 20),
        ("Maggi 2-Minute Noodles", "70g", 14),
        ("Haldiram's Bhujia Sev", "400g", 100),
        ("Britannia Good Day Cookies", "250g", 45),
        ("Oreo Chocolate Sandwich", "120g", 30),
        ("Doritos Nacho Cheese", "60g", 30),
        ("Kurkure Masala Munch", "90g", 20),
        ("Cadbury Dairy Milk", "52g", 40),
    ],
    "Personal Care": [
        ("Colgate MaxFresh Paste", "150g", 115),
        ("Dove Cream Beauty Bathing Bar", "3x100g", 175),
        ("Head & Shoulders Shampoo", "340ml", 325),
        ("Gillette Mach3 Razor", "1 pc", 299),
        ("Dettol Liquid Handwash", "200ml", 99),
        ("Nivea Body Lotion", "400ml", 350),
        ("Himalaya Purifying Neem Face Wash", "100ml", 150),
        ("Whisper Choice Ultra", "6 pads", 45),
    ]
}

def generate_mock_data():
    products_to_insert = []
    
    for category, items in CATEGORIES.items():
        for name, unit, base_price in items:
            canonical_name = name.lower().replace(" ", "-").replace("'", "")
            products_to_insert.append({
                "name": name,
                "canonical_name": f"{canonical_name}-{unit.lower().replace(' ', '')}",
                "category": category,
                "unit": unit,
                "image_url": f"https://picsum.photos/seed/{canonical_name}/300/300",
                "base_price": base_price
            })
    
    return products_to_insert

def seed_database():
    if not supabase:
        print("Supabase client not initialized. Skipping database seeding.")
        return
        
    print("Seeding database...")
    
    # 1. Insert Platforms
    print("Inserting platforms...")
    platform_res = supabase.table("platforms").insert(PLATFORMS).execute()
    platform_ids = {p["slug"]: p["id"] for p in platform_res.data}
    
    # 2. Insert Products
    print("Inserting products...")
    mock_products = generate_mock_data()
    # Remove base_price for db insertion
    db_products = [{k: v for k, v in p.items() if k != "base_price"} for p in mock_products]
    product_res = supabase.table("products").insert(db_products).execute()
    
    product_map = {p["canonical_name"]: p["id"] for p in product_res.data}
    
    # 3. Insert Price Records
    print("Inserting price records...")
    price_records = []
    pincode = "411001"
    
    for prod in mock_products:
        base_price = prod["base_price"]
        prod_id = product_map[prod["canonical_name"]]
        
        for platform_slug, platform_id in platform_ids.items():
            # Generate variance (-5% to +15%)
            variance = random.uniform(-0.05, 0.15)
            price = round(base_price * (1 + variance))
            
            # 80% chance of being in stock
            in_stock = random.random() < 0.8
            
            delivery_mins = random.choice([8, 10, 15, 20, 30, 45, 60])
            if platform_slug in ["blinkit", "zepto", "swiggy"]:
                delivery_mins = random.randint(8, 20)
            
            offer_text = None
            if random.random() < 0.3:
                offer_text = f"₹{random.randint(10, 50)} off via Bank Card"
                
            price_records.append({
                "product_id": prod_id,
                "platform_id": platform_id,
                "pincode": pincode,
                "price": price,
                "original_price": base_price if price < base_price else price + random.randint(5, 20),
                "in_stock": in_stock,
                "delivery_minutes": delivery_mins,
                "offer_text": offer_text,
                "source": "seed"
            })
            
    # Insert in batches to avoid payload too large
    batch_size = 50
    for i in range(0, len(price_records), batch_size):
        supabase.table("price_records").insert(price_records[i:i+batch_size]).execute()

    print("Database seeding completed successfully.")

if __name__ == "__main__":
    seed_database()
