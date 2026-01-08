import logging
import os

import requests

logger = logging.getLogger(__name__)


class FirecrawlClient:
    def crawl(self, url: str) -> str:
        api_key = os.getenv("FIRECRAWL_API_KEY")
        if not api_key:
            logger.warning("Firecrawl API key is not set.")
            return ""

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }
        
        # Using the scrape endpoint
        data = {
            "url": url,
            "formats": ["markdown"]
        }
        
        base_url = os.getenv("FIRECRAWL_BASE_URL", "https://api.firecrawl.dev")
        scrape_url = f"{base_url.rstrip('/')}/v1/scrape"
        
        try:
            response = requests.post(scrape_url, headers=headers, json=data)
            response.raise_for_status()
            result = response.json()
            
            if result.get("success"):
                return result.get("data", {}).get("markdown", "")
            else:
                logger.error(f"Firecrawl API error: {result}")
                return ""
        except Exception as e:
            logger.error(f"Failed to crawl with Firecrawl: {e}")
            return ""
