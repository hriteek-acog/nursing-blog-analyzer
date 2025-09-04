"""Extractor for allnurses.com content."""

import re
import asyncio
import aiohttp
from typing import Dict, Any, List, Optional
from bs4 import BeautifulSoup

from .base import BaseExtractor
from ..utils.helpers import clean_text, extract_numbers

class AllNursesExtractor(BaseExtractor):
    """Extractor for AllNurses.com website."""
    
    def can_handle(self, url: str) -> bool:
        """Check if this extractor can handle the given URL."""
        domain = self.get_domain(url)
        return 'allnurses.com' in domain
    
    async def fetch_page(self, url: str, timeout: int = 30) -> Optional[str]:
        """Enhanced fetch method with better headers for AllNurses."""
        
        # Enhanced headers specifically for AllNurses
        enhanced_headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        }
        
        session = self.session
        close_session = False
        
        if not session:
            connector = aiohttp.TCPConnector(limit=10, limit_per_host=5)
            timeout_obj = aiohttp.ClientTimeout(total=timeout)
            session = aiohttp.ClientSession(connector=connector, timeout=timeout_obj)
            close_session = True
        
        try:
            async with session.get(url, headers=enhanced_headers) as response:
                if response.status == 200:
                    content = await response.text()
                    self.logger.debug(f"Successfully fetched {url} - Content length: {len(content)}")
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

    def _extract_content_comprehensive(self, soup: BeautifulSoup) -> str:
        """Comprehensive content extraction using original analyzer1.py selectors."""
        
        # Enhanced content selectors based on the original code
        content_selectors = [
            '.ipsType_richText',
            '.cPost_contentWrap', 
            '.ipsContained',
            '[data-role="commentContent"]',
            '.ipsComment_content',
            'article',
            '.post-content',
            '.content',
            '.ipsType_normal',
            '.ipsType_medium',
            '.cPost_content',
            '.ipsPostContent',
            '.message-content',
            '.postContent',
            '.bbWrapper'
        ]
        
        content_text = ""
        for selector in content_selectors:
            elements = soup.select(selector)
            for element in elements:
                # Remove script and style elements
                for script in element(["script", "style", "nav", "header", "footer"]):
                    script.decompose()
                content_text += element.get_text(separator=' ', strip=True) + " "
        
        # If no specific content found, get general text but clean it
        if not content_text.strip():
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "header", "footer"]):
                script.decompose()
            content_text = soup.get_text(separator=' ', strip=True)
        
        # Clean and process content like original
        content_text = re.sub(r'\s+', ' ', content_text).strip()
        
        return content_text

    async def extract_content(self, url: str) -> Dict[str, Any]:
        """Extract content from AllNurses page with enhanced scraping."""
        
        html_content = await self.fetch_page(url)
        if not html_content:
            return self._empty_result(url, "Failed to fetch page content")
        
        soup = self.parse_html(html_content)
        
        # Use comprehensive extraction like original analyzer1.py
        content = self._extract_content_comprehensive(soup)
        
        # Extract metadata
        metadata = self.extract_metadata(soup)
        
        # Create result with comprehensive content
        result = {
            'url': url,
            'source': 'allnurses.com',
            'content_type': 'general',
            'metadata': metadata,
            'title': metadata.get('title', ''),
            'content': content,
            'raw_content': content,
            'content_length': len(content),
            'links': self._extract_links(soup, url),
            'processed_at': self._get_timestamp()
        }
        
        # Determine content type and extract additional info
        content_type = self._determine_content_type(url, soup)
        result['content_type'] = content_type
        
        # Extract hospital information if this appears to be hospital-related
        hospital_info = self._extract_hospital_mentions(content, metadata.get('title', ''))
        if hospital_info:
            result.update(hospital_info)
        
        if content_type == 'forum_thread':
            forum_data = await self._extract_forum_thread(url, soup, metadata)
            result.update(forum_data)
        elif content_type == 'blog_post':
            blog_data = await self._extract_blog_post(url, soup, metadata)
            result.update(blog_data)
        elif content_type == 'article':
            article_data = await self._extract_article(url, soup, metadata)
            result.update(article_data)
        
        return result

    def _extract_hospital_mentions(self, content: str, title: str) -> Dict[str, Any]:
        """Extract hospital names and related information from content."""
        hospital_info = {}
        
        # Common hospital name patterns and keywords
        hospital_patterns = [
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:Hospital|Medical Center|Health System|Medical|Healthcare)',
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:General|Regional|Community|University|Children\'s)',
            r'(?:Hospital|Medical Center|Health System):\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        ]
        
        found_hospitals = set()
        
        # Extract from title first
        combined_text = f"{title} {content}"
        
        for pattern in hospital_patterns:
            matches = re.findall(pattern, combined_text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                if len(match.strip()) > 2:
                    found_hospitals.add(match.strip())
        
        # Look for specific well-known hospital names
        well_known_hospitals = [
            'Cedars-Sinai', 'Mayo Clinic', 'Johns Hopkins', 'Cleveland Clinic',
            'Kaiser Permanente', 'UCSF', 'UCLA', 'USC', 'Stanford', 'UCSD',
            'Mount Sinai', 'NYU Langone', 'Houston Methodist', 'Texas Children\'s',
            'Boston Children\'s', 'Mass General', 'Brigham', 'Dana-Farber',
            'Memorial Sloan Kettering', 'MD Anderson', 'Seattle Children\'s',
            'UT Southwestern', 'Baylor', 'Vanderbilt', 'Emory', 'Duke'
        ]
        
        for hospital in well_known_hospitals:
            if hospital.lower() in combined_text.lower():
                found_hospitals.add(hospital)
        
        if found_hospitals:
            # Convert to hospital analysis format
            primary_hospital = list(found_hospitals)[0]  # Take the first one found
            
            hospital_info = {
                'hospital_name': primary_hospital,
                'mentioned_hospitals': list(found_hospitals),
                'reviews': [{'content': content[:500], 'source': 'forum_post'}],  # Simplified review format
                'total_score': None,  # Will be determined by LLM
                'rankings': {},
                'housing_info': []
            }
        
        return hospital_info
    
    def _determine_content_type(self, url: str, soup: BeautifulSoup) -> str:
        """Determine the type of content on the page."""
        
        url_lower = url.lower()
        page_text = soup.get_text().lower()
        
        # Check for forum thread indicators
        forum_indicators = [
            '/threads/', '/forums/', 'forum', 'discussion', 'thread'
        ]
        
        if any(indicator in url_lower for indicator in forum_indicators):
            return 'forum_thread'
        
        # Check for blog post indicators
        blog_indicators = [
            '/blog/', 'blog', 'personal-experience'
        ]
        
        if any(indicator in url_lower for indicator in blog_indicators):
            return 'blog_post'
        
        # Check for article indicators
        article_indicators = [
            '/articles/', 'article', 'news'
        ]
        
        if any(indicator in url_lower for indicator in article_indicators):
            return 'article'
        
        return 'general'
    
    async def _extract_forum_thread(self, url: str, soup: BeautifulSoup, metadata: Dict) -> Dict[str, Any]:
        """Extract forum thread content with posts and replies."""
        
        result = {
            'url': url,
            'source': 'allnurses.com',
            'content_type': 'forum_thread',
            'metadata': metadata,
            'title': metadata.get('title'),
            'thread_starter': None,
            'posts': [],
            'reply_count': 0,
            'view_count': 0,
            'tags': [],
            'raw_content': soup.get_text()
        }
        
        # Extract thread title
        title_selectors = [
            'h1.p-title-value',
            '.thread-title',
            'h1',
            '.title'
        ]
        
        for selector in title_selectors:
            title_element = soup.select_one(selector)
            if title_element:
                result['title'] = clean_text(title_element.get_text())
                break
        
        # Extract posts/replies
        result['posts'] = self._extract_posts(soup)
        result['reply_count'] = len(result['posts']) - 1 if result['posts'] else 0
        
        # Extract view count and other stats
        stats = self._extract_thread_stats(soup)
        result.update(stats)
        
        # Extract tags
        result['tags'] = self._extract_thread_tags(soup)
        
        return result
    
    async def _extract_blog_post(self, url: str, soup: BeautifulSoup, metadata: Dict) -> Dict[str, Any]:
        """Extract blog post content."""
        
        result = {
            'url': url,
            'source': 'allnurses.com',
            'content_type': 'blog_post',
            'metadata': metadata,
            'title': metadata.get('title'),
            'content': '',
            'author': metadata.get('author'),
            'published_date': metadata.get('published_date'),
            'tags': [],
            'comments': [],
            'likes': 0,
            'raw_content': soup.get_text()
        }
        
        # Extract main content
        content_selectors = [
            '.blog-entry-content',
            '.entry-content',
            '.post-content',
            'article .content',
            '.main-content'
        ]
        
        result['content'] = self.extract_text_content(soup, content_selectors)
        
        # Extract author information
        result['author'] = self._extract_author_info(soup)
        
        # Extract engagement metrics
        engagement = self._extract_engagement_metrics(soup)
        result.update(engagement)
        
        # Extract comments
        result['comments'] = self._extract_comments(soup)
        
        # Extract tags
        result['tags'] = self._extract_tags(soup)
        
        return result
    
    async def _extract_article(self, url: str, soup: BeautifulSoup, metadata: Dict) -> Dict[str, Any]:
        """Extract article content."""
        
        result = {
            'url': url,
            'source': 'allnurses.com',
            'content_type': 'article',
            'metadata': metadata,
            'title': metadata.get('title'),
            'content': '',
            'author': metadata.get('author'),
            'published_date': metadata.get('published_date'),
            'category': None,
            'tags': [],
            'comments': [],
            'raw_content': soup.get_text()
        }
        
        # Extract main content
        content_selectors = [
            '.article-content',
            '.entry-content',
            'article .content',
            '.main-content',
            '.post-content'
        ]
        
        result['content'] = self.extract_text_content(soup, content_selectors)
        
        # Extract author
        result['author'] = self._extract_author_info(soup)
        
        # Extract category
        result['category'] = self._extract_category(soup)
        
        # Extract comments
        result['comments'] = self._extract_comments(soup)
        
        # Extract tags
        result['tags'] = self._extract_tags(soup)
        
        return result
    
    async def _extract_general_content(self, url: str, soup: BeautifulSoup, metadata: Dict) -> Dict[str, Any]:
        """Extract general content from the page."""
        
        result = {
            'url': url,
            'source': 'allnurses.com',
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
    
    def _extract_posts(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract forum posts from the thread."""
        
        posts = []
        
        # AllNurses forum post selectors
        post_selectors = [
            '.message',
            '.post',
            '.forum-post',
            '[data-content="message"]'
        ]
        
        for selector in post_selectors:
            post_elements = soup.select(selector)
            if post_elements:
                break
        else:
            return posts
        
        for post_element in post_elements:
            post_data = self._extract_single_post(post_element)
            if post_data:
                posts.append(post_data)
        
        return posts
    
    def _extract_single_post(self, post_element) -> Optional[Dict[str, Any]]:
        """Extract data from a single forum post."""
        
        try:
            # Extract post content
            content_selectors = [
                '.message-content',
                '.post-content', 
                '.bbWrapper',
                '.content'
            ]
            
            content = ""
            for selector in content_selectors:
                content_element = post_element.select_one(selector)
                if content_element:
                    content = clean_text(content_element.get_text())
                    break
            
            if not content or len(content) < 10:
                return None
            
            # Extract author information
            author_info = self._extract_post_author(post_element)
            
            # Extract timestamp
            timestamp = self._extract_post_timestamp(post_element)
            
            # Extract reaction counts (likes, etc.)
            reactions = self._extract_post_reactions(post_element)
            
            post_data = {
                'content': content,
                'author': author_info.get('username'),
                'author_title': author_info.get('title'),
                'author_post_count': author_info.get('post_count'),
                'timestamp': timestamp,
                'likes': reactions.get('likes', 0),
                'reactions': reactions,
                'post_number': self._extract_post_number(post_element)
            }
            
            return post_data
            
        except Exception as e:
            self.logger.debug(f"Error extracting post: {e}")
            return None
    
    def _extract_post_author(self, post_element) -> Dict[str, Any]:
        """Extract author information from a post."""
        
        author_info = {}
        
        # Username
        username_selectors = [
            '.username',
            '.message-name',
            '.author-name',
            '[data-user-id]'
        ]
        
        for selector in username_selectors:
            username_element = post_element.select_one(selector)
            if username_element:
                author_info['username'] = clean_text(username_element.get_text())
                break
        
        # Author title/role
        title_selectors = [
            '.user-title',
            '.member-title',
            '.author-title'
        ]
        
        for selector in title_selectors:
            title_element = post_element.select_one(selector)
            if title_element:
                author_info['title'] = clean_text(title_element.get_text())
                break
        
        # Post count
        post_count_selectors = [
            '.message-count',
            '.post-count',
            '[data-post-count]'
        ]
        
        for selector in post_count_selectors:
            count_element = post_element.select_one(selector)
            if count_element:
                count_text = count_element.get_text()
                numbers = extract_numbers(count_text)
                if numbers:
                    author_info['post_count'] = int(numbers[0])
                break
        
        return author_info
    
    def _extract_post_timestamp(self, post_element) -> Optional[str]:
        """Extract timestamp from a post."""
        
        timestamp_selectors = [
            'time[datetime]',
            '.datetime',
            '.message-date',
            '.post-date'
        ]
        
        for selector in timestamp_selectors:
            time_element = post_element.select_one(selector)
            if time_element:
                # Try datetime attribute first
                datetime_attr = time_element.get('datetime')
                if datetime_attr:
                    return datetime_attr
                
                # Fall back to text content
                return clean_text(time_element.get_text())
        
        return None
    
    def _extract_post_reactions(self, post_element) -> Dict[str, int]:
        """Extract reaction counts from a post."""
        
        reactions = {}
        
        # Look for reaction elements
        reaction_selectors = [
            '.reaction-count',
            '.likes',
            '.message-reaction',
            '[data-reaction]'
        ]
        
        for selector in reaction_selectors:
            reaction_elements = post_element.select(selector)
            for element in reaction_elements:
                reaction_type = element.get('data-reaction', 'like')
                count_text = element.get_text()
                numbers = extract_numbers(count_text)
                if numbers:
                    reactions[reaction_type] = int(numbers[0])
        
        # Default like count if none found
        if not reactions:
            like_selectors = ['.like-count', '.thumbs-up']
            for selector in like_selectors:
                like_element = post_element.select_one(selector)
                if like_element:
                    numbers = extract_numbers(like_element.get_text())
                    if numbers:
                        reactions['likes'] = int(numbers[0])
                    break
        
        return reactions
    
    def _extract_post_number(self, post_element) -> Optional[int]:
        """Extract post number in the thread."""
        
        number_selectors = [
            '[data-post-number]',
            '.post-number',
            '.message-number'
        ]
        
        for selector in number_selectors:
            number_element = post_element.select_one(selector)
            if number_element:
                number_attr = number_element.get('data-post-number')
                if number_attr:
                    try:
                        return int(number_attr)
                    except ValueError:
                        pass
                
                numbers = extract_numbers(number_element.get_text())
                if numbers:
                    return int(numbers[0])
        
        return None
    
    def _extract_thread_stats(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract thread statistics."""
        
        stats = {}
        
        # View count
        view_selectors = [
            '.view-count',
            '[data-view-count]',
            '.stats-views'
        ]
        
        for selector in view_selectors:
            view_element = soup.select_one(selector)
            if view_element:
                numbers = extract_numbers(view_element.get_text())
                if numbers:
                    stats['view_count'] = int(numbers[0])
                break
        
        # Reply count
        reply_selectors = [
            '.reply-count',
            '[data-reply-count]',
            '.stats-replies'
        ]
        
        for selector in reply_selectors:
            reply_element = soup.select_one(selector)
            if reply_element:
                numbers = extract_numbers(reply_element.get_text())
                if numbers:
                    stats['reply_count'] = int(numbers[0])
                break
        
        return stats
    
    def _extract_thread_tags(self, soup: BeautifulSoup) -> List[str]:
        """Extract tags from thread."""
        
        tags = []
        
        tag_selectors = [
            '.tags a',
            '.thread-tags a',
            '.prefixes .prefix'
        ]
        
        for selector in tag_selectors:
            tag_elements = soup.select(selector)
            for element in tag_elements:
                tag_text = clean_text(element.get_text())
                if tag_text:
                    tags.append(tag_text)
        
        return list(set(tags))
    
    def _extract_author_info(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract author information."""
        
        author_selectors = [
            '.author-name',
            '.by-author',
            '.entry-author',
            '[rel="author"]'
        ]
        
        for selector in author_selectors:
            author_element = soup.select_one(selector)
            if author_element:
                return clean_text(author_element.get_text())
        
        return None
    
    def _extract_engagement_metrics(self, soup: BeautifulSoup) -> Dict[str, int]:
        """Extract engagement metrics like likes, shares, etc."""
        
        metrics = {}
        
        # Like count
        like_selectors = [
            '.like-count',
            '.thumbs-up',
            '[data-likes]'
        ]
        
        for selector in like_selectors:
            like_element = soup.select_one(selector)
            if like_element:
                numbers = extract_numbers(like_element.get_text())
                if numbers:
                    metrics['likes'] = int(numbers[0])
                break
        
        # Share count
        share_selectors = [
            '.share-count',
            '[data-shares]'
        ]
        
        for selector in share_selectors:
            share_element = soup.select_one(selector)
            if share_element:
                numbers = extract_numbers(share_element.get_text())
                if numbers:
                    metrics['shares'] = int(numbers[0])
                break
        
        return metrics
    
    def _extract_comments(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract comments from the page."""
        
        comments = []
        
        comment_selectors = [
            '.comment',
            '.reply',
            '.comment-content'
        ]
        
        for selector in comment_selectors:
            comment_elements = soup.select(selector)
            if comment_elements:
                break
        else:
            return comments
        
        for comment_element in comment_elements:
            comment_data = self._extract_single_comment(comment_element)
            if comment_data:
                comments.append(comment_data)
        
        return comments
    
    def _extract_single_comment(self, comment_element) -> Optional[Dict[str, Any]]:
        """Extract data from a single comment."""
        
        try:
            content = clean_text(comment_element.get_text())
            if not content or len(content) < 10:
                return None
            
            # Extract author
            author_element = comment_element.select_one('.comment-author, .author')
            author = clean_text(author_element.get_text()) if author_element else None
            
            # Extract timestamp
            time_element = comment_element.select_one('time, .comment-date')
            timestamp = None
            if time_element:
                timestamp = time_element.get('datetime') or clean_text(time_element.get_text())
            
            # Extract votes/reactions
            upvotes = 0
            downvotes = 0
            
            upvote_element = comment_element.select_one('.upvote, .thumbs-up')
            if upvote_element:
                numbers = extract_numbers(upvote_element.get_text())
                if numbers:
                    upvotes = int(numbers[0])
            
            downvote_element = comment_element.select_one('.downvote, .thumbs-down')
            if downvote_element:
                numbers = extract_numbers(downvote_element.get_text())
                if numbers:
                    downvotes = int(numbers[0])
            
            return {
                'text': content,
                'author': author,
                'timestamp': timestamp,
                'upvotes': upvotes,
                'downvotes': downvotes,
                'net_votes': upvotes - downvotes
            }
            
        except Exception as e:
            self.logger.debug(f"Error extracting comment: {e}")
            return None
    
    def _extract_category(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract category/section information."""
        
        category_selectors = [
            '.category',
            '.section',
            '.breadcrumb a:last-child',
            '.post-category'
        ]
        
        for selector in category_selectors:
            category_element = soup.select_one(selector)
            if category_element:
                return clean_text(category_element.get_text())
        
        return None
    
    def _extract_tags(self, soup: BeautifulSoup) -> List[str]:
        """Extract tags from the page."""
        
        tags = []
        
        tag_selectors = [
            '.tags a',
            '.post-tags a',
            '[rel="tag"]',
            '.tag'
        ]
        
        for selector in tag_selectors:
            tag_elements = soup.select(selector)
            for element in tag_elements:
                tag_text = clean_text(element.get_text())
                if tag_text:
                    tags.append(tag_text)
        
        return list(set(tags))
    
    def _empty_result(self, url: str, error_message: str) -> Dict[str, Any]:
        """Return empty result with error message."""
        return {
            'url': url,
            'source': 'allnurses.com',
            'content_type': 'error',
            'error': error_message,
            'metadata': {},
            'content': '',
            'raw_content': ''
        }

    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract all links from the page."""
        links = []
        for link in soup.find_all('a', href=True):
            href = link['href']
            if href.startswith('http'):
                links.append(href)
            elif href.startswith('/'):
                links.append(f"https://allnurses.com{href}")
        return links[:50]  # Limit to first 50 links
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        import datetime
        return datetime.datetime.now().isoformat()
