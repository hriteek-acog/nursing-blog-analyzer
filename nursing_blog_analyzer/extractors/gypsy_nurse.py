"""
Extractor for The Gypsy Nurse blog content.
"""

import logging
from typing import Dict, Any, List, Optional
from urllib.parse import urljoin, urlparse
import re
from bs4 import BeautifulSoup

from .base import BaseExtractor


class GypsyNurseExtractor(BaseExtractor):
    """Extractor for The Gypsy Nurse blog content."""
    
    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger(__name__)
        
    def can_handle(self, url: str) -> bool:
        """Check if this extractor can handle the given URL."""
        return 'thegypsynurse.com' in url.lower()
    
    async def extract_content(self, url: str) -> Dict[str, Any]:
        """Extract content from The Gypsy Nurse blog."""
        try:
            self.logger.info(f"Extracting content from The Gypsy Nurse: {url}")
            
            # Fetch the page content
            html_content = await self.fetch_page(url)
            if not html_content:
                return self._empty_result(url, "Failed to fetch page content")
            
            soup = self.parse_html(html_content)
            
            # Extract the main content
            content = self._extract_content(soup)
            
            # Extract metadata
            metadata = self._extract_metadata(soup)
            
            # Determine content type
            content_type = self._determine_content_type(url, soup)
            
            return {
                'url': url,
                'source': 'thegypsynurse.com',
                'content_type': content_type,
                'metadata': metadata,
                'title': metadata.get('title', ''),
                'content': content,
                'raw_content': content,
                'content_length': len(content),
                'links': self._extract_links(soup, url),
                'processed_at': self._get_timestamp(),
                'reviews': [{'content': content[:500], 'source': 'blog_post'}] if content else [],
                'total_score': None,
                'rankings': {},
                'housing_info': []
            }
            
        except Exception as e:
            self.logger.error(f"Error extracting from The Gypsy Nurse: {str(e)}")
            return self._empty_result(url, f"Extraction error: {str(e)}")
    
    def _extract_content(self, soup: BeautifulSoup) -> str:
        """Extract main blog content from The Gypsy Nurse."""
        content_parts = []
        
        # Try common blog content selectors
        selectors = [
            'article .entry-content',
            '.post-content',
            '.blog-content',
            'article .content',
            '.entry-content',
            '.post-body',
            'main article',
            '.single-post .content',
            '.blog-post-content',
            'article',
            '.post',
            '.entry'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                for element in elements:
                    # Remove unwanted elements
                    for unwanted in element.select('script, style, nav, .sidebar, .comments'):
                        unwanted.decompose()
                    
                    text = element.get_text(strip=True, separator=' ')
                    if text and len(text) > 100:  # Only add substantial content
                        content_parts.append(text)
                break
        
        # If no specific selectors work, try to extract from body
        if not content_parts:
            body = soup.find('body')
            if body:
                # Remove navigation, sidebar, footer elements
                for unwanted in body.select('nav, .nav, header, footer, .sidebar, .menu, script, style'):
                    unwanted.decompose()
                
                # Get text from remaining content
                text = body.get_text(strip=True, separator=' ')
                if text:
                    content_parts.append(text)
        
        return ' '.join(content_parts)
    
    def _extract_metadata(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract metadata from the page."""
        metadata = {}
        
        # Title
        title_tag = soup.find('title')
        if title_tag:
            metadata['title'] = title_tag.get_text(strip=True)
        
        # Meta description
        desc_tag = soup.find('meta', attrs={'name': 'description'})
        if desc_tag:
            metadata['description'] = desc_tag.get('content', '')
        
        # Open Graph title
        og_title = soup.find('meta', attrs={'property': 'og:title'})
        if og_title:
            metadata['og_title'] = og_title.get('content', '')
        
        # Author
        author_tag = soup.find('meta', attrs={'name': 'author'})
        if author_tag:
            metadata['author'] = author_tag.get('content', '')
        
        # Publication date
        date_selectors = [
            'meta[property="article:published_time"]',
            'meta[name="date"]',
            'time[datetime]',
            '.published',
            '.date'
        ]
        
        for selector in date_selectors:
            date_element = soup.select_one(selector)
            if date_element:
                if date_element.name == 'meta':
                    metadata['published_date'] = date_element.get('content', '')
                else:
                    metadata['published_date'] = date_element.get('datetime', '') or date_element.get_text(strip=True)
                break
        
        return metadata
    
    def _determine_content_type(self, url: str, soup: BeautifulSoup) -> str:
        """Determine the type of content based on URL and page content."""
        url_lower = url.lower()
        
        if 'blog' in url_lower or 'post' in url_lower:
            return 'blog_post'
        elif 'article' in url_lower:
            return 'article'
        else:
            return 'general'
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract relevant links from the page."""
        links = []
        
        # Find all links
        for link in soup.find_all('a', href=True):
            href = link['href']
            
            # Convert relative URLs to absolute
            if href.startswith('/'):
                href = urljoin(base_url, href)
            elif href.startswith('#'):
                continue  # Skip anchor links
            
            # Only include relevant links
            if href.startswith('http') and any(domain in href for domain in ['thegypsynurse.com']):
                links.append(href)
        
        return list(set(links))  # Remove duplicates
    
    def _empty_result(self, url: str, error_message: str) -> Dict[str, Any]:
        """Return empty result with error message."""
        return {
            'url': url,
            'source': 'thegypsynurse.com',
            'content_type': 'error',
            'error': error_message,
            'metadata': {},
            'content': '',
            'raw_content': ''
        }
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().isoformat()
