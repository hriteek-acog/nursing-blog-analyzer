"""Utility helper functions."""

import re
import logging
from pathlib import Path
from urllib.parse import urlparse
from typing import List, Optional
from datetime import datetime

def validate_url(url: str) -> bool:
    """Validate if a URL is properly formatted."""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False

def load_urls_from_file(file_path: Path) -> List[str]:
    """Load URLs from a text file, one per line."""
    urls = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                url = line.strip()
                if url and not url.startswith('#') and validate_url(url):
                    urls.append(url)
    except Exception as e:
        logging.error(f"Error reading URLs from file: {e}")
    
    return urls

def clean_text(text: str) -> str:
    """Clean and normalize text content."""
    if not text:
        return ""
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove common HTML entities
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&amp;', '&')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&quot;', '"')
    
    return text.strip()

def extract_domain(url: str) -> Optional[str]:
    """Extract domain from URL."""
    try:
        parsed = urlparse(url)
        return parsed.netloc.lower()
    except Exception:
        return None

def is_hospital_url(url: str) -> bool:
    """Check if URL is likely a hospital-related page."""
    domain = extract_domain(url)
    if not domain:
        return False
    
    hospital_indicators = [
        'hospital', 'medical', 'health', 'nursing', 'review'
    ]
    
    url_lower = url.lower()
    return any(indicator in url_lower for indicator in hospital_indicators)

def is_blog_url(url: str) -> bool:
    """Check if URL is likely a blog post."""
    blog_indicators = [
        'blog', 'post', 'article', 'story', 'experience'
    ]
    
    url_lower = url.lower()
    return any(indicator in url_lower for indicator in blog_indicators)

def determine_url_type(url: str) -> str:
    """Determine if URL is hospital or blog type."""
    if is_hospital_url(url):
        return 'hospital'
    elif is_blog_url(url):
        return 'blog'
    else:
        return 'auto'

def setup_logging(level: str = "INFO", log_file: Optional[str] = None):
    """Setup logging configuration."""
    
    handlers = [logging.StreamHandler()]
    
    if log_file:
        handlers.append(logging.FileHandler(log_file))
    
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=handlers
    )

def truncate_text(text: str, max_length: int = 1000) -> str:
    """Truncate text to maximum length."""
    if len(text) <= max_length:
        return text
    
    return text[:max_length-3] + "..."

def extract_numbers(text: str) -> List[float]:
    """Extract numeric values from text."""
    pattern = r'\d+\.?\d*'
    matches = re.findall(pattern, text)
    return [float(match) for match in matches if match]

def format_timestamp() -> str:
    """Get formatted timestamp."""
    return datetime.now().isoformat()

def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe file creation."""
    # Remove or replace invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    filename = filename.strip('. ')
    
    # Ensure it's not empty
    if not filename:
        filename = 'output'
    
    return filename

def batch_list(items: List, batch_size: int) -> List[List]:
    """Split list into batches of specified size."""
    batches = []
    for i in range(0, len(items), batch_size):
        batches.append(items[i:i + batch_size])
    return batches
