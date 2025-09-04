"""Base extractor class for content extraction."""

import asyncio
import aiohttp
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

from ..utils.helpers import clean_text, extract_domain

class BaseExtractor(ABC):
    """Base class for content extractors."""
    
    def __init__(self, session: Optional[aiohttp.ClientSession] = None):
        self.session = session
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Common headers for web scraping
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    @abstractmethod
    def can_handle(self, url: str) -> bool:
        """Check if this extractor can handle the given URL."""
        pass
    
    @abstractmethod
    async def extract_content(self, url: str) -> Dict[str, Any]:
        """Extract content from the URL."""
        pass
    
    async def fetch_page(self, url: str, timeout: int = 30) -> Optional[str]:
        """Fetch page content with retry logic."""
        
        session = self.session
        close_session = False
        
        if not session:
            session = aiohttp.ClientSession()
            close_session = True
        
        try:
            async with session.get(url, headers=self.headers, timeout=timeout) as response:
                if response.status == 200:
                    content = await response.text()
                    self.logger.debug(f"Successfully fetched {url}")
                    return content
                else:
                    self.logger.warning(f"HTTP {response.status} for {url}")
                    return None
                    
        except asyncio.TimeoutError:
            self.logger.warning(f"Timeout fetching {url}")
            return None
        except Exception as e:
            self.logger.error(f"Error fetching {url}: {str(e)}")
            return None
        finally:
            if close_session:
                await session.close()
    
    def parse_html(self, html_content: str) -> BeautifulSoup:
        """Parse HTML content using BeautifulSoup."""
        return BeautifulSoup(html_content, 'html.parser')
    
    def extract_text_content(self, soup: BeautifulSoup, selectors: List[str]) -> str:
        """Extract text content using CSS selectors."""
        content_parts = []
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                # Remove script and style elements
                for script in element(["script", "style"]):
                    script.decompose()
                
                text = element.get_text(separator=' ', strip=True)
                if text:
                    content_parts.append(text)
        
        combined_content = ' '.join(content_parts)
        return clean_text(combined_content)
    
    def extract_metadata(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract common metadata from the page."""
        metadata = {}
        
        # Title
        title_tag = soup.find('title')
        if title_tag:
            metadata['title'] = clean_text(title_tag.get_text())
        
        # Meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            metadata['description'] = clean_text(meta_desc.get('content', ''))
        
        # Meta keywords
        meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
        if meta_keywords:
            metadata['keywords'] = clean_text(meta_keywords.get('content', ''))
        
        # Author
        author_meta = soup.find('meta', attrs={'name': 'author'})
        if author_meta:
            metadata['author'] = clean_text(author_meta.get('content', ''))
        
        # Published date
        date_selectors = [
            'meta[property="article:published_time"]',
            'meta[name="date"]',
            'time[datetime]',
            '.date',
            '.published',
            '.post-date'
        ]
        
        for selector in date_selectors:
            date_element = soup.select_one(selector)
            if date_element:
                date_value = date_element.get('content') or date_element.get('datetime') or date_element.get_text()
                if date_value:
                    metadata['published_date'] = clean_text(date_value)
                    break
        
        return metadata
    
    def extract_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract all links from the page."""
        links = []
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            full_url = urljoin(base_url, href)
            links.append(full_url)
        
        return list(set(links))  # Remove duplicates
    
    def filter_relevant_content(self, content: str, keywords: List[str]) -> bool:
        """Check if content contains relevant keywords."""
        content_lower = content.lower()
        return any(keyword.lower() in content_lower for keyword in keywords)
    
    def extract_ratings(self, soup: BeautifulSoup) -> Dict[str, float]:
        """Extract rating information from the page."""
        ratings = {}
        
        # Common rating patterns
        rating_selectors = [
            '.rating',
            '.score',
            '.stars',
            '[data-rating]',
            '.review-score'
        ]
        
        for selector in rating_selectors:
            elements = soup.select(selector)
            for element in elements:
                # Try to extract numeric rating
                rating_text = element.get_text()
                rating_attr = element.get('data-rating')
                
                if rating_attr:
                    try:
                        ratings['overall'] = float(rating_attr)
                    except ValueError:
                        pass
                
                # Extract from text
                import re
                rating_pattern = r'(\d+(?:\.\d+)?)\s*(?:out of|/)\s*(\d+)'
                match = re.search(rating_pattern, rating_text)
                if match:
                    score = float(match.group(1))
                    max_score = float(match.group(2))
                    ratings['overall'] = score
                    ratings['max_score'] = max_score
        
        return ratings
    
    def get_domain(self, url: str) -> str:
        """Get domain from URL."""
        return extract_domain(url) or ""
    
    def should_extract_comments(self, url: str) -> bool:
        """Determine if comments should be extracted for this URL."""
        # By default, extract comments for certain domains
        domain = self.get_domain(url)
        comment_domains = ['allnurses.com', 'reddit.com', 'facebook.com']
        return any(cd in domain for cd in comment_domains)
