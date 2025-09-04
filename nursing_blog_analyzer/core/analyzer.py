"""Core analyzer for nursing blog content."""

import asyncio
import aiohttp
import logging
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from datetime import datetime

from ..config.settings import Settings
from ..extractors import TravelNursingCentralExtractor, AllNursesExtractor, GypsyNurseExtractor
from ..utils.helpers import determine_url_type, batch_list
from .llm_analyzer import LLMAnalyzer

@dataclass
class AnalysisResult:
    """Analysis result dataclass."""
    url: str
    source: str
    content_type: str
    analysis_type: str
    raw_data: Dict[str, Any]
    llm_analysis: Dict[str, Any]
    summary: Dict[str, Any]
    processed_at: str
    error: Optional[str] = None

class NursingBlogAnalyzer:
    """Main analyzer for nursing blog content."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(__name__)
        
        # Initialize LLM analyzer
        self.llm_analyzer = LLMAnalyzer(settings)
        
        # Initialize extractors
        self.extractors = [
            TravelNursingCentralExtractor(),
            AllNursesExtractor(),
            GypsyNurseExtractor()
        ]
    
    async def analyze_hospital(self, url: str) -> Dict[str, Any]:
        """Analyze a hospital review page."""
        
        self.logger.info(f"Analyzing hospital: {url}")
        
        try:
            # Extract content
            raw_data = await self._extract_content(url)
            if raw_data.get('error'):
                return self._create_error_result(url, raw_data['error'])
            
            # Analyze with LLM for hospital-specific insights
            llm_analysis = await self.llm_analyzer.analyze_hospital_content(raw_data)
            
            # Create summary
            summary = self._create_hospital_summary(raw_data, llm_analysis)
            
            result = AnalysisResult(
                url=url,
                source=raw_data.get('source', 'unknown'),
                content_type=raw_data.get('content_type', 'hospital_review'),
                analysis_type='hospital',
                raw_data=raw_data,
                llm_analysis=llm_analysis,
                summary=summary,
                processed_at=datetime.now().isoformat()
            )
            
            return self._result_to_dict(result)
            
        except Exception as e:
            self.logger.error(f"Error analyzing hospital {url}: {str(e)}")
            return self._create_error_result(url, str(e))
    
    async def analyze_blog(self, url: str) -> Dict[str, Any]:
        """Analyze a travel nursing blog post."""
        
        self.logger.info(f"Analyzing blog: {url}")
        
        try:
            # Extract content
            raw_data = await self._extract_content(url)
            if raw_data.get('error'):
                return self._create_error_result(url, raw_data['error'])
            
            # Analyze with LLM for blog-specific insights
            llm_analysis = await self.llm_analyzer.analyze_blog_content(raw_data)
            
            # Create summary
            summary = self._create_blog_summary(raw_data, llm_analysis)
            
            result = AnalysisResult(
                url=url,
                source=raw_data.get('source', 'unknown'),
                content_type=raw_data.get('content_type', 'blog_post'),
                analysis_type='blog',
                raw_data=raw_data,
                llm_analysis=llm_analysis,
                summary=summary,
                processed_at=datetime.now().isoformat()
            )
            
            return self._result_to_dict(result)
            
        except Exception as e:
            self.logger.error(f"Error analyzing blog {url}: {str(e)}")
            return self._create_error_result(url, str(e))
    
    async def batch_analyze(self, urls: List[str], analysis_type: str = 'auto', 
                          max_concurrent: int = 5, progress=None, task_id=None) -> List[Dict[str, Any]]:
        """Analyze multiple URLs in batches."""
        
        self.logger.info(f"Starting batch analysis of {len(urls)} URLs")
        
        results = []
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def analyze_single_url(url: str) -> Dict[str, Any]:
            async with semaphore:
                try:
                    # Determine analysis type
                    if analysis_type == 'auto':
                        url_type = determine_url_type(url)
                    else:
                        url_type = analysis_type
                    
                    # Analyze based on type
                    if url_type == 'hospital':
                        result = await self.analyze_hospital(url)
                    elif url_type == 'blog':
                        result = await self.analyze_blog(url)
                    else:
                        # Try to analyze as general content
                        result = await self._analyze_general_content(url)
                    
                    if progress and task_id:
                        progress.update(task_id, advance=1)
                    
                    return result
                    
                except Exception as e:
                    self.logger.error(f"Error in batch analysis for {url}: {str(e)}")
                    return self._create_error_result(url, str(e))
        
        # Process URLs concurrently
        tasks = [analyze_single_url(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions and convert to regular results
        final_results = []
        for result in results:
            if isinstance(result, Exception):
                self.logger.error(f"Exception in batch analysis: {str(result)}")
                continue
            final_results.append(result)
        
        self.logger.info(f"Completed batch analysis. {len(final_results)} successful results")
        return final_results
    
    async def _extract_content(self, url: str) -> Dict[str, Any]:
        """Extract content using appropriate extractor."""
        
        # Find suitable extractor
        extractor = None
        for ext in self.extractors:
            if ext.can_handle(url):
                extractor = ext
                break
        
        if not extractor:
            return {'error': f'No suitable extractor found for URL: {url}'}
        
        # Create session for the extractor
        async with aiohttp.ClientSession() as session:
            extractor.session = session
            try:
                content = await extractor.extract_content(url)
                return content
            except Exception as e:
                self.logger.error(f"Extraction error for {url}: {str(e)}")
                return {'error': f'Extraction failed: {str(e)}'}
    
    async def _analyze_general_content(self, url: str) -> Dict[str, Any]:
        """Analyze general content that doesn't fit specific categories."""
        
        self.logger.info(f"Analyzing general content: {url}")
        
        try:
            # Extract content
            raw_data = await self._extract_content(url)
            if raw_data.get('error'):
                return self._create_error_result(url, raw_data['error'])
            
            # Analyze with LLM for general insights
            llm_analysis = await self.llm_analyzer.analyze_general_content(raw_data)
            
            # Create summary
            summary = self._create_general_summary(raw_data, llm_analysis)
            
            result = AnalysisResult(
                url=url,
                source=raw_data.get('source', 'unknown'),
                content_type=raw_data.get('content_type', 'general'),
                analysis_type='general',
                raw_data=raw_data,
                llm_analysis=llm_analysis,
                summary=summary,
                processed_at=datetime.now().isoformat()
            )
            
            return self._result_to_dict(result)
            
        except Exception as e:
            self.logger.error(f"Error analyzing general content {url}: {str(e)}")
            return self._create_error_result(url, str(e))
    
    def _create_hospital_summary(self, raw_data: Dict[str, Any], llm_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Create summary for hospital analysis."""
        
        summary = {
            'hospital_name': raw_data.get('hospital_name', 'Unknown'),
            'overall_rating': llm_analysis.get('overall_rating', 0),
            'total_score': raw_data.get('total_score'),
            'review_count': len(raw_data.get('reviews', [])),
            'positive_aspects': llm_analysis.get('positive_aspects', []),
            'negative_aspects': llm_analysis.get('negative_aspects', []), 
            'recommendation': llm_analysis.get('recommendation', ''),
            'key_themes': llm_analysis.get('key_themes', []),
            'confidence_score': llm_analysis.get('confidence_score', 0),
            'housing_options': len(raw_data.get('housing_info', [])),
            'rankings': raw_data.get('rankings', {})
        }
        
        return summary
    
    def _create_blog_summary(self, raw_data: Dict[str, Any], llm_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Create summary for blog analysis."""
        
        summary = {
            'title': raw_data.get('title', 'Unknown'),
            'sentiment': llm_analysis.get('sentiment', 'neutral'),
            'rating': llm_analysis.get('rating', 5),
            'summary_text': llm_analysis.get('summary', ''),
            'positive_points': llm_analysis.get('positive_points', []),
            'complaints': llm_analysis.get('complaints', []),
            'recommendations': llm_analysis.get('recommendations', []),
            'key_insights': llm_analysis.get('key_insights', []),
            'confidence_score': llm_analysis.get('confidence_score', 0),
            'comment_count': len(raw_data.get('comments', [])),
            'engagement_metrics': {
                'likes': raw_data.get('likes', 0),
                'shares': raw_data.get('shares', 0),
                'comments': len(raw_data.get('comments', []))
            }
        }
        
        return summary
    
    def _create_general_summary(self, raw_data: Dict[str, Any], llm_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Create summary for general content analysis."""
        
        summary = {
            'title': raw_data.get('title', 'Unknown'),
            'content_type': raw_data.get('content_type', 'general'),
            'summary_text': llm_analysis.get('summary', ''),
            'key_points': llm_analysis.get('key_points', []),
            'sentiment': llm_analysis.get('sentiment', 'neutral'),
            'relevance_score': llm_analysis.get('relevance_score', 0),
            'confidence_score': llm_analysis.get('confidence_score', 0),
            'topics': llm_analysis.get('topics', [])
        }
        
        return summary
    
    def _result_to_dict(self, result: AnalysisResult) -> Dict[str, Any]:
        """Convert AnalysisResult to dictionary."""
        
        return {
            'url': result.url,
            'source': result.source,
            'content_type': result.content_type,
            'analysis_type': result.analysis_type,
            'summary': result.summary,
            'llm_analysis': result.llm_analysis,
            'raw_data': result.raw_data,
            'processed_at': result.processed_at,
            'error': result.error
        }
    
    def _create_error_result(self, url: str, error_message: str) -> Dict[str, Any]:
        """Create error result."""
        
        return {
            'url': url,
            'source': 'unknown',
            'content_type': 'error',
            'analysis_type': 'error',
            'summary': {'error': error_message},
            'llm_analysis': {},
            'raw_data': {},
            'processed_at': datetime.now().isoformat(),
            'error': error_message
        }
