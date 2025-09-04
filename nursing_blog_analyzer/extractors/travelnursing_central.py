"""Extractor for travelnursingcentral.com content."""

import re
from typing import Dict, Any, List, Optional
from bs4 import BeautifulSoup

from .base import BaseExtractor
from ..utils.helpers import clean_text, extract_numbers

class TravelNursingCentralExtractor(BaseExtractor):
    """Extractor for Travel Nursing Central website."""
    
    def can_handle(self, url: str) -> bool:
        """Check if this extractor can handle the given URL."""
        domain = self.get_domain(url)
        return 'travelnursingcentral.com' in domain
    
    async def extract_content(self, url: str) -> Dict[str, Any]:
        """Extract content from Travel Nursing Central page."""
        
        html_content = await self.fetch_page(url)
        if not html_content:
            return self._empty_result(url, "Failed to fetch page content")
        
        soup = self.parse_html(html_content)
        
        # Extract metadata
        metadata = self.extract_metadata(soup)
        
        # Determine content type based on URL and content
        content_type = self._determine_content_type(url, soup)
        
        if content_type == 'hospital_review':
            return await self._extract_hospital_review(url, soup, metadata)
        elif content_type == 'blog_post':
            return await self._extract_blog_post(url, soup, metadata)
        else:
            return await self._extract_general_content(url, soup, metadata)
    
    def _determine_content_type(self, url: str, soup: BeautifulSoup) -> str:
        """Determine the type of content on the page."""
        
        url_lower = url.lower()
        page_text = soup.get_text().lower()
        
        # Check for hospital review indicators
        hospital_indicators = [
            'hospital review', 'hospital rating', 'members_only',
            'total score', 'rankings', 'friendliness'
        ]
        
        if any(indicator in url_lower or indicator in page_text for indicator in hospital_indicators):
            return 'hospital_review'
        
        # Check for blog post indicators  
        blog_indicators = [
            'blog', 'article', 'post', 'experience', 'story'
        ]
        
        if any(indicator in url_lower for indicator in blog_indicators):
            return 'blog_post'
        
        return 'general'
    
    async def _extract_hospital_review(self, url: str, soup: BeautifulSoup, metadata: Dict) -> Dict[str, Any]:
        """Extract hospital review content."""
        
        result = {
            'url': url,
            'source': 'travelnursingcentral.com',
            'content_type': 'hospital_review',
            'metadata': metadata,
            'hospital_name': None,
            'total_score': None,
            'score_1_year': None,
            'rankings': {},
            'reviews': [],
            'housing_info': [],
            'raw_content': soup.get_text()
        }
        
        # Extract hospital name
        result['hospital_name'] = self._extract_hospital_name(soup)
        
        # Extract scores
        scores = self._extract_scores(soup)
        result['total_score'] = scores.get('total_score')
        result['score_1_year'] = scores.get('score_1_year')
        
        # Extract detailed rankings
        result['rankings'] = self._extract_rankings(soup)
        
        # Extract individual reviews
        result['reviews'] = self._extract_reviews(soup)
        
        # Extract housing information
        result['housing_info'] = self._extract_housing_info(soup)
        
        return result
    
    async def _extract_blog_post(self, url: str, soup: BeautifulSoup, metadata: Dict) -> Dict[str, Any]:
        """Extract blog post content."""
        
        result = {
            'url': url,
            'source': 'travelnursingcentral.com',
            'content_type': 'blog_post',
            'metadata': metadata,
            'title': metadata.get('title'),
            'content': '',
            'author': metadata.get('author'),
            'published_date': metadata.get('published_date'),
            'tags': [],
            'comments': [],
            'raw_content': soup.get_text()
        }
        
        # Extract main content
        content_selectors = [
            '.post-content',
            '.entry-content', 
            '.article-content',
            'article',
            '.content',
            'main'
        ]
        
        result['content'] = self.extract_text_content(soup, content_selectors)
        
        # Extract tags/categories
        result['tags'] = self._extract_tags(soup)
        
        # Extract comments if present
        result['comments'] = self._extract_comments(soup)
        
        return result
    
    async def _extract_general_content(self, url: str, soup: BeautifulSoup, metadata: Dict) -> Dict[str, Any]:
        """Extract general content from the page."""
        
        result = {
            'url': url,
            'source': 'travelnursingcentral.com',
            'content_type': 'general',
            'metadata': metadata,
            'title': metadata.get('title'),
            'content': '',
            'links': [],
            'raw_content': soup.get_text()
        }
        
        # Extract main content
        content_selectors = [
            'main',
            '.content',
            '.main-content',
            'article',
            '.post',
            'body'
        ]
        
        result['content'] = self.extract_text_content(soup, content_selectors)
        result['links'] = self.extract_links(soup, url)
        
        return result
    
    def _extract_hospital_name(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract hospital name from the page."""
        
        text = soup.get_text()
        
        # Common patterns for hospital name
        patterns = [
            r"Travel Nursing Hospital Review of:\s*(.+?)(?:\*\*|\n|$)",
            r"Hospital Review of:\s*(.+?)(?:\*\*|\n|$)",
            r"Hospital:\s*(.+?)(?:\n|$)",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                name = match.group(1).strip()
                # Clean up the name
                name = re.sub(r'\*+', '', name).strip()
                if name:
                    return name
        
        # Try to extract from title
        title_selectors = ['h1', '.hospital-name', '.title']
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                text = clean_text(element.get_text())
                if 'hospital' in text.lower():
                    return text
        
        return None
    
    def _extract_scores(self, soup: BeautifulSoup) -> Dict[str, float]:
        """Extract total score and 1-year score."""
        
        scores = {}
        text = soup.get_text()
        
        # Look for score patterns
        score_patterns = [
            r"Total Score.*?(\d+(?:\.\d+)?)",
            r"Overall.*?(\d+(?:\.\d+)?)",
            r"Score.*?(\d+(?:\.\d+)?)"
        ]
        
        for pattern in score_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match and match.group(1):
                try:
                    scores['total_score'] = float(match.group(1))
                    break
                except (ValueError, TypeError):
                    continue
        
        # Look for 1-year score (more complex pattern)
        year_pattern = r"1\s*year.*?(\d+(?:\.\d+)?)"
        match = re.search(year_pattern, text, re.IGNORECASE)
        if match and match.group(1):
            try:
                scores['score_1_year'] = float(match.group(1))
            except (ValueError, TypeError):
                pass
        
        return scores
    
    def _extract_rankings(self, soup: BeautifulSoup) -> Dict[str, float]:
        """Extract individual ranking scores."""
        
        rankings = {}
        text = soup.get_text()
        
        # Define ranking categories and their patterns
        ranking_patterns = {
            "friendliness_acceptance": r"Friendliness and acceptance.*?(\d+(?:\.\d+)?)",
            "skills_expansion": r"expand your skills.*?(\d+(?:\.\d+)?)",
            "hospital_technology": r"Hospital Technology.*?(\d+(?:\.\d+)?)",
            "location": r"Location.*?nice area.*?(\d+(?:\.\d+)?)",
            "cafeteria_food": r"Cafeteria food.*?(\d+(?:\.\d+)?)",
            "parking": r"Parking.*?(\d+(?:\.\d+)?)",
            "physical_layout": r"Physical layout.*?(\d+(?:\.\d+)?)",
            "hospital_appeal": r"Hospital appeal.*?(\d+(?:\.\d+)?)",
            "orientation": r"orientation geared toward travelers.*?(\d+(?:\.\d+)?)",
            "system_initiation": r"Simplicity being initiated.*?(\d+(?:\.\d+)?)",
            "reputation": r"Reputation of the hospital.*?(\d+(?:\.\d+)?)",
            "doctor_friendliness": r"How nice are the doctors.*?(\d+(?:\.\d+)?)",
            "staffing_office": r"Friendliness of staffing office.*?(\d+(?:\.\d+)?)",
            "work_scheduling": r"work scheduling procedure.*?(\d+(?:\.\d+)?)",
            "system_efficiency": r"How efficient is their system.*?(\d+(?:\.\d+)?)",
            "nurse_patient_ratio": r"nurse to patient ratio.*?(\d+(?:\.\d+)?)",
            "staffing_level": r"How well staffed.*?(\d+(?:\.\d+)?)",
            "workload_satisfaction": r"happy were you with your workload.*?(\d+(?:\.\d+)?)",
            "staff_morale": r"Staff morale.*?(\d+(?:\.\d+)?)",
            "recommendation": r"recommend this hospital.*?(\d+(?:\.\d+)?)?"
        }
        
        for category, pattern in ranking_patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match and match.group(1):
                try:
                    rankings[category] = float(match.group(1))
                except (ValueError, TypeError):
                    continue
        
        return rankings
    
    def _extract_reviews(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract individual review comments."""
        
        reviews = []
        text = soup.get_text()
        
        # Pattern to find review sections
        review_pattern = r"I worked in the (.+?department\(s\).*?)(?=\*\d{2}/\d{2}/\d{4}\*|I worked in the|$)"
        matches = re.findall(review_pattern, text, re.DOTALL)
        
        for match in matches:
            # Extract date if present
            date_match = re.search(r'\*(\d{2}/\d{2}/\d{4})\*', match)
            date = date_match.group(1) if date_match else None
            
            # Clean up the review text
            review_text = re.sub(r'\*\d{2}/\d{2}/\d{4}\*', '', match).strip()
            review_text = clean_text(review_text)
            
            if len(review_text) > 20:  # Filter out very short fragments
                review_data = {
                    'text': review_text,
                    'date': date,
                    'department': self._extract_department(review_text)
                }
                reviews.append(review_data)
        
        return reviews
    
    def _extract_department(self, review_text: str) -> Optional[str]:
        """Extract department from review text."""
        dept_pattern = r"I worked in the (.+?) department"
        match = re.search(dept_pattern, review_text, re.IGNORECASE)
        return match.group(1).strip() if match else None
    
    def _extract_housing_info(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract housing information."""
        
        housing_info = []
        text = soup.get_text()
        
        # Pattern for housing information
        housing_pattern = r"Housing was approximately (.+?) mile\(s\) from the hospital.*?The name of the housing complex was\s*(.+?)\s*\. Housing was located in city of (.+?)\. On a scale from 1 to 5, I would rate it a (\d+)\.?(.*?)(?=Return to top|Housing was|$)"
        
        matches = re.findall(housing_pattern, text, re.DOTALL)
        
        for match in matches:
            housing_data = {
                'distance_miles': match[0].strip(),
                'complex_name': match[1].strip(),
                'city': match[2].strip(),
                'rating': int(match[3]) if match[3].isdigit() else None,
                'comments': clean_text(match[4]) if match[4] else None
            }
            housing_info.append(housing_data)
        
        return housing_info
    
    def _extract_tags(self, soup: BeautifulSoup) -> List[str]:
        """Extract tags/categories from the page."""
        
        tags = []
        
        # Look for tag/category elements
        tag_selectors = [
            '.tags a',
            '.categories a', 
            '.post-tags a',
            '[rel="tag"]'
        ]
        
        for selector in tag_selectors:
            elements = soup.select(selector)
            for element in elements:
                tag_text = clean_text(element.get_text())
                if tag_text:
                    tags.append(tag_text)
        
        return list(set(tags))  # Remove duplicates
    
    def _extract_comments(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract comments from the page."""
        
        comments = []
        
        # Common comment selectors
        comment_selectors = [
            '.comment',
            '.comments .comment-content',
            '.wp-comment-content'
        ]
        
        for selector in comment_selectors:
            elements = soup.select(selector)
            for element in elements:
                comment_text = clean_text(element.get_text())
                if comment_text and len(comment_text) > 10:
                    
                    # Try to extract author and date
                    author_element = element.find_previous_sibling(class_=['comment-author', 'author'])
                    date_element = element.find_previous_sibling(class_=['comment-date', 'date'])
                    
                    comment_data = {
                        'text': comment_text,
                        'author': clean_text(author_element.get_text()) if author_element else None,
                        'date': clean_text(date_element.get_text()) if date_element else None,
                        'upvotes': 0,  # TNC doesn't typically have voting
                        'downvotes': 0
                    }
                    comments.append(comment_data)
        
        return comments
    
    def _empty_result(self, url: str, error_message: str) -> Dict[str, Any]:
        """Return empty result with error message."""
        return {
            'url': url,
            'source': 'travelnursingcentral.com',
            'content_type': 'error',
            'error': error_message,
            'metadata': {},
            'content': '',
            'raw_content': ''
        }
