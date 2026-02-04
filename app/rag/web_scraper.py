"""
Web Scraper Module
==================
Scrapes content from target website and prepares it for RAG system.
"""

import aiohttp
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
import structlog
import asyncio
from urllib.parse import urljoin, urlparse

from app.core.config import settings

logger = structlog.get_logger(__name__)


class WebScraper:
    """
    Website content scraper.
    Extracts page content as text.
    """
    
    def __init__(self, base_url: str = None):
        self.base_url = base_url or settings.target_website_url
        self.visited_urls: set = set()
        self.max_pages = 50  # Maximum page limit
        
    async def fetch_page(self, url: str) -> Optional[str]:
        """Fetch HTML content of a single page"""
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
                async with session.get(url, headers=headers, timeout=10) as response:
                    if response.status == 200:
                        return await response.text()
                    else:
                        logger.warning(f"Failed to fetch {url}: {response.status}")
                        return None
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None
    
    def extract_text(self, html: str) -> str:
        """Extract clean text from HTML"""
        soup = BeautifulSoup(html, 'lxml')
        
        # Remove script and style tags
        for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
            tag.decompose()
        
        # Extract text
        text = soup.get_text(separator='\n', strip=True)
        
        # Clean up multiple whitespace
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        return '\n'.join(lines)
    
    def extract_links(self, html: str, base_url: str) -> List[str]:
        """Extract links from page"""
        soup = BeautifulSoup(html, 'lxml')
        links = []
        
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            full_url = urljoin(base_url, href)
            
            # Only get links from same domain
            if urlparse(full_url).netloc == urlparse(self.base_url).netloc:
                links.append(full_url)
        
        return list(set(links))
    
    async def scrape_page(self, url: str) -> Optional[Dict[str, str]]:
        """
        Scrape a single page.
        
        Returns:
            {"url": str, "title": str, "content": str, "html": str} or None
        """
        if url in self.visited_urls:
            return None
        
        self.visited_urls.add(url)
        
        html = await self.fetch_page(url)
        if not html:
            return None
        
        soup = BeautifulSoup(html, 'lxml')
        title = soup.title.string if soup.title else url
        content = self.extract_text(html)
        
        # Skip pages with too little content
        if len(content) < 100:
            return None
        
        return {
            "url": url,
            "title": title.strip() if title else "",
            "content": content,
            "html": html  # Keep HTML for link extraction
        }
    
    async def scrape_website(self, max_pages: int = None) -> List[Dict[str, str]]:
        """
        Scrape entire website.
        
        Args:
            max_pages: Maximum number of pages
        
        Returns:
            [{"url": str, "title": str, "content": str}, ...]
        """
        max_pages = max_pages or self.max_pages
        results = []
        to_visit = [self.base_url]
        
        logger.info(f"Starting website scrape: {self.base_url}")
        
        while to_visit and len(results) < max_pages:
            url = to_visit.pop(0)
            
            if url in self.visited_urls:
                continue
            
            page_data = await self.scrape_page(url)
            
            if page_data:
                results.append(page_data)
                logger.info(f"Scraped: {page_data['title'][:50]}...")
                
                # Extract links from cached HTML (prevents duplicate requests)
                new_links = self.extract_links(page_data["html"], url)
                for link in new_links:
                    if link not in self.visited_urls and link not in to_visit:
                        to_visit.append(link)
            
            # Rate limiting
            await asyncio.sleep(0.5)
        
        logger.info(f"Scraping completed. Total pages: {len(results)}")
        return results


# Singleton instance
web_scraper = WebScraper()
