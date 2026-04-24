import os
import httpx
import logging
from database import get_supabase

logger = logging.getLogger(__name__)

async def process_price_alerts():
    """
    Checks active alerts against latest price records and sends emails if target reached.
    """
    supabase = get_supabase()
    resend_api_key = os.getenv("RESEND_API_KEY")
    
    if not resend_api_key:
        logger.warning("RESEND_API_KEY not set. Price alerts will not be sent.")
        return

    try:
        # Get active alerts
        alerts_resp = supabase.table("price_alerts").select("id, email, product_id, platform_id, target_price, pincode").eq("is_active", True).execute()
        if not alerts_resp.data:
            return
            
        alerts = alerts_resp.data
        
        # Get products to resolve names
        products_resp = supabase.table("products").select("id, name, image_url").execute()
        products_map = {p["id"]: p for p in products_resp.data} if products_resp.data else {}

        # Get platforms
        platforms_resp = supabase.table("platforms").select("id, name, base_url").execute()
        platforms_map = {p["id"]: p for p in platforms_resp.data} if platforms_resp.data else {}

        triggered_alerts = []

        for alert in alerts:
            product_id = alert["product_id"]
            target_price = alert["target_price"]
            pincode = alert["pincode"]
            
            # Find latest price
            query = supabase.table("price_records").select("price, platform_id, fetched_at").eq("product_id", product_id).eq("pincode", pincode).order("fetched_at", desc=True).limit(10)
            
            if alert.get("platform_id"):
                query = query.eq("platform_id", alert["platform_id"])
                
            price_resp = query.execute()
            
            if not price_resp.data:
                continue
                
            latest_price = price_resp.data[0]["price"]
            platform_id = price_resp.data[0]["platform_id"]
            
            if latest_price <= target_price:
                # Trigger!
                product = products_map.get(product_id, {})
                platform = platforms_map.get(platform_id, {})
                
                await send_alert_email(
                    api_key=resend_api_key,
                    to_email=alert["email"],
                    product_name=product.get("name", "Product"),
                    price=latest_price,
                    target_price=target_price,
                    platform_name=platform.get("name", "Platform"),
                    image_url=product.get("image_url", ""),
                    link=platform.get("base_url", "https://quickcart.vercel.app")
                )
                
                triggered_alerts.append(alert["id"])

        # Mark alerts as inactive
        for alert_id in triggered_alerts:
            supabase.table("price_alerts").update({
                "is_active": False,
                "triggered_at": "now()"
            }).eq("id", alert_id).execute()

    except Exception as e:
        logger.error(f"Error processing price alerts: {e}")

async def send_alert_email(api_key: str, to_email: str, product_name: str, price: float, target_price: float, platform_name: str, image_url: str, link: str):
    html_body = f"""
    <div style="font-family: sans-serif; max-w-md; margin: auto; padding: 20px; border: 1px solid #e5e7eb; border-radius: 12px;">
        <h2 style="color: #10B981;">🎉 Price Drop Alert!</h2>
        <p>Your tracked item is now below your target price of ₹{target_price}.</p>
        <div style="display: flex; gap: 16px; margin: 20px 0;">
            <img src="{image_url}" alt="{product_name}" style="width: 80px; height: 80px; border-radius: 8px; object-fit: cover;"/>
            <div>
                <h3 style="margin: 0;">{product_name}</h3>
                <p style="margin: 4px 0; color: #4B5563;">Now <strong style="color: #10B981; font-size: 18px;">₹{price}</strong> on {platform_name}</p>
            </div>
        </div>
        <a href="{link}" style="display: inline-block; padding: 12px 24px; background: #10B981; color: white; text-decoration: none; border-radius: 8px; font-weight: bold;">Shop Now</a>
    </div>
    """

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "from": "QuickCart Alerts <alerts@resend.dev>",
        "to": [to_email],
        "subject": f"🎉 Price Alert: {product_name} is now ₹{price}!",
        "html": html_body
    }

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post("https://api.resend.com/emails", json=payload, headers=headers)
            resp.raise_for_status()
            logger.info(f"Alert email sent to {to_email} for {product_name}")
    except Exception as e:
        logger.error(f"Failed to send email via Resend: {e}")
