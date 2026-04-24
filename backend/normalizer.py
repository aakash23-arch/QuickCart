import logging
from typing import Optional, List
from rapidfuzz import fuzz
from database import get_supabase

logger = logging.getLogger(__name__)

class ProductNormalizer:
    def __init__(self):
        self.supabase = get_supabase()
        self.canonical_names_cache = {}
        self.match_threshold = 80.0

    def get_canonical_names(self, pincode: str) -> List[str]:
        if pincode not in self.canonical_names_cache:
            # We fetch all products as a fallback since products don't strictly depend on pincode yet
            response = self.supabase.table("products").select("canonical_name").execute()
            if response.data:
                self.canonical_names_cache[pincode] = [item["canonical_name"] for item in response.data]
            else:
                self.canonical_names_cache[pincode] = []
        return self.canonical_names_cache[pincode]

    def match_product(self, scraped_name: str, pincode: str, platform: str) -> Optional[str]:
        canonical_names = self.get_canonical_names(pincode)
        
        best_match = None
        best_score = 0.0

        for canonical_name in canonical_names:
            # Replace hyphens for better matching with human readable scraped names
            clean_canonical = canonical_name.replace("-", " ")
            score = fuzz.token_sort_ratio(scraped_name.lower(), clean_canonical.lower())
            
            if score > best_score:
                best_score = score
                best_match = canonical_name

        if best_score >= self.match_threshold:
            return best_match
        
        # Log to unmatched products
        self._log_unmatched(scraped_name, pincode, platform)
        return None

    def _log_unmatched(self, scraped_name: str, pincode: str, platform: str):
        try:
            # Check if exists
            response = self.supabase.table("unmatched_products").select("id, count").eq("scraped_name", scraped_name).eq("platform", platform).eq("pincode", pincode).execute()
            
            if response.data and len(response.data) > 0:
                # Update
                record = response.data[0]
                self.supabase.table("unmatched_products").update({
                    "count": record["count"] + 1,
                    "last_seen": "now()"
                }).eq("id", record["id"]).execute()
            else:
                # Insert
                self.supabase.table("unmatched_products").insert({
                    "platform": platform,
                    "scraped_name": scraped_name,
                    "pincode": pincode,
                }).execute()
        except Exception as e:
            logger.error(f"Failed to log unmatched product {scraped_name}: {str(e)}")

normalizer = ProductNormalizer()
