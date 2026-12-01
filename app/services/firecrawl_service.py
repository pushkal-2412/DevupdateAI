import re
import httpx
from typing import Dict, Any, List, Optional
from app.config import settings

class FirecrawlService:
    """
    Collects actual software release notes from official sources.
    Uses Firecrawl API when FIRECRAWL_API_KEY is configured.
    Provides verifiable collection from official repositories.
    """

    @property
    def api_key(self) -> Optional[str]:
        return settings.FIRECRAWL_API_KEY.strip() if settings.FIRECRAWL_API_KEY else None

    @property
    def base_url(self) -> str:
        return settings.FIRECRAWL_BASE_URL.rstrip('/')

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and len(self.api_key) > 5 and not self.api_key.lower().startswith("demo"))

    async def scrape_url(self, url: str) -> Dict[str, Any]:
        """
        Scrapes a single official URL using Firecrawl API.
        If Firecrawl API key is not configured, returns clear unavailable status.
        """
        if not self.is_configured:
            return {
                "success": False,
                "url": url,
                "error": "Firecrawl API key is not configured. Live scraping via Firecrawl is unavailable.",
                "data": None
            }

        try:
            async with httpx.AsyncClient(timeout=35.0) as client:
                resp = await client.post(
                    f"{self.base_url}/scrape",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "url": url,
                        "formats": ["markdown"],
                        "pageOptions": {"onlyMainContent": True}
                    }
                )
                if resp.status_code == 200:
                    data = resp.json()
                    markdown = data.get("data", {}).get("markdown", "")
                    title = data.get("data", {}).get("metadata", {}).get("title", url)
                    return {
                        "success": True,
                        "url": url,
                        "title": title,
                        "markdown": markdown,
                        "source": "Firecrawl API"
                    }
                else:
                    return {
                        "success": False,
                        "url": url,
                        "error": f"Firecrawl API returned status code {resp.status_code}: {resp.text[:200]}",
                        "data": None
                    }
        except Exception as e:
            return {
                "success": False,
                "url": url,
                "error": f"Connection to Firecrawl API failed: {str(e)}",
                "data": None
            }

    async def fetch_official_github_releases(self, repo_path: str, max_releases: int = 3) -> List[Dict[str, Any]]:
        """
        Fetches verifiable release data directly from official GitHub repository releases API
        (https://api.github.com/repos/{owner}/{repo}/releases).
        This provides real, official software updates with verifiable version numbers,
        commit tags, author notes, and publish dates.
        """
        api_url = f"https://api.github.com/repos/{repo_path}/releases"
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "DevUpdateAI-CollegeProject/1.0"
        }

        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(api_url, headers=headers)
            if resp.status_code != 200:
                raise RuntimeError(f"GitHub API returned status {resp.status_code}: {resp.text[:150]}")
            
            releases_data = resp.json()
            if not isinstance(releases_data, list):
                return []

            results = []
            for item in releases_data[:max_releases]:
                tag = item.get("tag_name", "")
                name = item.get("name") or tag
                body = item.get("body") or ""
                pub_date = item.get("published_at", "")[:10]
                html_url = item.get("html_url", "")

                results.append({
                    "title": name,
                    "version": tag.lstrip("v"),
                    "release_date": pub_date,
                    "raw_content": body,
                    "source_url": html_url
                })
            return results

firecrawl_service = FirecrawlService()
