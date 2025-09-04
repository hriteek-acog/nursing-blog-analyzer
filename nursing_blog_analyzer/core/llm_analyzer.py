"""LLM analyzer for nursing content analysis."""

import json
import logging
from typing import Dict, Any, List, Optional
from openai import AzureOpenAI, OpenAI

from ..config.settings import Settings
from ..utils.helpers import truncate_text

class LLMAnalyzer:
    """LLM-powered analyzer for nursing content."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(__name__)
        
        # Initialize LLM client
        self.client = self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the appropriate LLM client."""
        
        # Check if configuration is available
        if not self.settings.is_configured():
            self.logger.warning("LLM not configured, analysis will use fallback methods")
            return None
        
        try:
            if self.settings.llm_config.provider == "azure_openai":
                return AzureOpenAI(**self.settings.get_llm_client_kwargs())
            elif self.settings.llm_config.provider == "openai":
                return OpenAI(**self.settings.get_llm_client_kwargs())
            else:
                raise ValueError(f"Unsupported LLM provider: {self.settings.llm_config.provider}")
        except Exception as e:
            self.logger.warning(f"Failed to initialize LLM client: {e}")
            return None
    
    async def analyze_hospital_content(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze hospital review content using LLM."""
        
        try:
            # Check if LLM client is available
            if not self.client:
                self.logger.info("LLM not available, using fallback analysis")
                return self._get_fallback_hospital_analysis(raw_data)
            
            # Prepare content for analysis
            content = self._prepare_hospital_content(raw_data)
            
            # Create hospital analysis prompt
            prompt = self._create_hospital_prompt(content, raw_data)
            
            # Get LLM analysis
            response = self._call_llm(prompt, "hospital_analysis")
            
            # Parse and validate response
            analysis = self._parse_llm_response(response)
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error in hospital LLM analysis: {str(e)}")
            return self._get_fallback_hospital_analysis(raw_data)
    
    async def analyze_blog_content(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze blog content using LLM."""
        
        try:
            # Check if LLM client is available
            if not self.client:
                self.logger.info("LLM not available, using fallback analysis")
                return self._get_fallback_blog_analysis(raw_data)
            
            # Prepare content for analysis
            content = self._prepare_blog_content(raw_data)
            
            # Create blog analysis prompt
            prompt = self._create_blog_prompt(content, raw_data)
            
            # Get LLM analysis
            response = self._call_llm(prompt, "blog_analysis")
            
            # Parse and validate response
            analysis = self._parse_llm_response(response)
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error in blog LLM analysis: {str(e)}")
            return self._get_fallback_blog_analysis(raw_data)
    
    async def analyze_general_content(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze general content using LLM."""
        
        try:
            # Check if LLM client is available
            if not self.client:
                self.logger.info("LLM not available, using fallback analysis")
                return self._get_fallback_general_analysis(raw_data)
            
            # Prepare content for analysis
            content = self._prepare_general_content(raw_data)
            
            # Create general analysis prompt
            prompt = self._create_general_prompt(content, raw_data)
            
            # Get LLM analysis
            response = self._call_llm(prompt, "general_analysis")
            
            # Parse and validate response
            analysis = self._parse_llm_response(response)
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error in general LLM analysis: {str(e)}")
            return self._get_fallback_general_analysis(raw_data)
    
    def _prepare_hospital_content(self, raw_data: Dict[str, Any]) -> str:
        """Prepare hospital content for LLM analysis."""
        
        content_parts = []
        
        # Hospital name
        if raw_data.get('hospital_name'):
            content_parts.append(f"Hospital: {raw_data['hospital_name']}")
        
        # Scores
        if raw_data.get('total_score'):
            content_parts.append(f"Total Score: {raw_data['total_score']}")
        
        # Rankings
        if raw_data.get('rankings'):
            rankings_text = "Rankings:\\n"
            for category, score in raw_data['rankings'].items():
                rankings_text += f"- {category}: {score}\\n"
            content_parts.append(rankings_text)
        
        # Reviews
        if raw_data.get('reviews'):
            reviews_text = "Forum Content:\\n"
            for i, review in enumerate(raw_data['reviews'][:5]):  # Limit to first 5 reviews
                # Handle both 'text' and 'content' keys for different sources
                review_content = review.get('text') or review.get('content', '')
                reviews_text += f"Post {i+1}: {truncate_text(review_content, 500)}\\n"
            content_parts.append(reviews_text)
            
        # Also include the main content if available
        if raw_data.get('content') and not raw_data.get('reviews'):
            content_parts.append(f"Content: {truncate_text(raw_data['content'], 1000)}")
        elif raw_data.get('content') and len(raw_data.get('content', '')) > 1000:
            # Include additional content beyond reviews
            content_parts.append(f"Additional Content: {truncate_text(raw_data['content'], 1000)}")
        
        # Housing info
        if raw_data.get('housing_info'):
            housing_text = "Housing Information:\\n"
            for housing in raw_data['housing_info']:
                housing_text += f"- {housing.get('complex_name', 'Unknown')} in {housing.get('city', 'Unknown')}, Rating: {housing.get('rating', 'N/A')}/5\\n"
            content_parts.append(housing_text)
        
        return "\\n\\n".join(content_parts)
    
    def _prepare_blog_content(self, raw_data: Dict[str, Any]) -> str:
        """Prepare blog content for LLM analysis."""
        
        content_parts = []
        
        # Title
        if raw_data.get('title'):
            content_parts.append(f"Title: {raw_data['title']}")
        
        # Main content
        if raw_data.get('content'):
            content_parts.append(f"Content: {truncate_text(raw_data['content'], 2000)}")
        
        # Comments (for allnurses.com)
        if raw_data.get('comments'):
            comments_text = "Comments:\\n"
            for i, comment in enumerate(raw_data['comments'][:3]):  # Limit to first 3 comments
                comment_text = comment.get('text', '')
                upvotes = comment.get('upvotes', 0)
                downvotes = comment.get('downvotes', 0)
                comments_text += f"Comment {i+1} (↑{upvotes} ↓{downvotes}): {truncate_text(comment_text, 200)}\\n"
            content_parts.append(comments_text)
        
        # Posts (for forum threads)
        if raw_data.get('posts'):
            posts_text = "Forum Posts:\\n"
            for i, post in enumerate(raw_data['posts'][:3]):  # Limit to first 3 posts
                post_text = post.get('content', '')
                likes = post.get('likes', 0)
                posts_text += f"Post {i+1} (♥{likes}): {truncate_text(post_text, 200)}\\n"
            content_parts.append(posts_text)
        
        return "\\n\\n".join(content_parts)
    
    def _prepare_general_content(self, raw_data: Dict[str, Any]) -> str:
        """Prepare general content for LLM analysis."""
        
        content_parts = []
        
        # Title
        if raw_data.get('title'):
            content_parts.append(f"Title: {raw_data['title']}")
        
        # Main content
        if raw_data.get('content'):
            content_parts.append(f"Content: {truncate_text(raw_data['content'], 2000)}")
        
        # Metadata
        metadata = raw_data.get('metadata', {})
        if metadata.get('description'):
            content_parts.append(f"Description: {metadata['description']}")
        
        return "\\n\\n".join(content_parts)
    
    def _create_hospital_prompt(self, content: str, raw_data: Dict[str, Any]) -> str:
        """Create prompt for hospital analysis."""
        
        # Check if this is forum content (from AllNurses)
        is_forum_content = raw_data.get('source') == 'allnurses.com' or 'forum' in raw_data.get('content_type', '')
        
        if is_forum_content:
            prompt = f"""
Analyze the following nursing forum discussion about a hospital/healthcare facility. Extract insights about the hospital from nurses' conversations and experiences.

Forum Discussion Content:
{content}

Hospital: {raw_data.get('hospital_name', 'Unknown')}

Please provide your analysis in the following JSON structure:
{{
    "overall_rating": <number 1-10 based on sentiment and mentions>,
    "positive_aspects": ["list of positive points mentioned about the hospital"],
    "negative_aspects": ["list of concerns or negative aspects mentioned"],
    "recommendation": "<recommendation for travel nurses based on forum content>",
    "key_themes": ["list of key themes from the discussion"],
    "confidence_score": <0.0-1.0 based on amount and quality of information>,
    "detailed_analysis": {{
        "program_quality": "<analysis of residency/nursing programs mentioned>",
        "application_process": "<insights about application and hiring process>",
        "work_environment": "<any mentions of work environment>",
        "staff_culture": "<insights about staff culture and relationships>",
        "location_benefits": "<any location or facility benefits mentioned>",
        "concerns_raised": "<any concerns or issues raised by nurses>"
    }},
    "summary": "<brief summary of what nurses are saying about this hospital>",
    "red_flags": ["list of potential concerns for travel nurses"],
    "highlights": ["list of positive highlights mentioned in discussion"]
}}

Only return the JSON, no additional text.
"""
        else:
            prompt = f"""
Analyze the following hospital review data for travel nurses. Provide a comprehensive analysis in JSON format.

Hospital Data:
{content}

Please provide your analysis in the following JSON structure:
{{
    "overall_rating": <number 1-10>,
    "positive_aspects": ["list of positive points"],
    "negative_aspects": ["list of negative points"],
    "recommendation": "<detailed recommendation for travel nurses>",
    "key_themes": ["list of key themes from reviews"],
    "confidence_score": <0.0-1.0>,
    "detailed_analysis": {{
        "work_environment": "<analysis of work environment>",
        "staff_relations": "<analysis of staff relationships>",
        "patient_care": "<analysis of patient care quality>",
        "technology_resources": "<analysis of technology and resources>",
        "location_housing": "<analysis of location and housing>",
        "professional_development": "<analysis of learning opportunities>"
    }},
    "summary": "<brief overall summary>",
    "red_flags": ["list of potential red flags"],
    "highlights": ["list of positive highlights"]
}}

Only return the JSON, no additional text.
"""
        return prompt
    
    def _create_blog_prompt(self, content: str, raw_data: Dict[str, Any]) -> str:
        """Create prompt for blog analysis."""
        
        prompt = f"""
Analyze the following travel nursing blog content. Extract sentiment, key insights, and provide structured feedback.

Blog Content:
{content}

Please provide your analysis in the following JSON structure:
{{
    "sentiment": "<positive/negative/neutral>",
    "rating": <number 1-10>,
    "summary": "<comprehensive summary of the content>",
    "positive_points": ["list of positive aspects mentioned"],
    "complaints": ["list of complaints or negative aspects"],
    "recommendations": ["list of recommendations or advice given"],
    "key_insights": ["list of key insights for travel nurses"],
    "confidence_score": <0.0-1.0>,
    "topics_covered": ["list of main topics discussed"],
    "target_audience": "<who this content is most relevant for>",
    "actionable_advice": ["list of actionable advice points"],
    "experience_level": "<beginner/intermediate/advanced/general>",
    "geographic_relevance": ["list of relevant locations/regions if mentioned"]
}}

Only return the JSON, no additional text.
"""
        return prompt
    
    def _create_general_prompt(self, content: str, raw_data: Dict[str, Any]) -> str:
        """Create prompt for general content analysis."""
        
        prompt = f"""
Analyze the following content for relevance to travel nursing. Extract key information and insights.

Content:
{content}

Please provide your analysis in the following JSON structure:
{{
    "relevance_score": <0.0-1.0>,
    "sentiment": "<positive/negative/neutral>",
    "summary": "<summary of the content>",
    "key_points": ["list of key points"],
    "nursing_relevance": "<explanation of relevance to nursing>",
    "confidence_score": <0.0-1.0>,
    "topics": ["list of main topics"],
    "content_type": "<type of content: informational/personal_experience/news/other>",
    "value_assessment": "<assessment of value for travel nurses>",
    "recommendations": ["list of any recommendations or advice"]
}}

Only return the JSON, no additional text.
"""
        return prompt
    
    def _call_llm(self, prompt: str, analysis_type: str) -> str:
        """Make LLM API call."""
        
        if not self.client:
            raise Exception("LLM client not available")
        
        try:
            response = self.client.chat.completions.create(
                model=self.settings.get_model_name(),
                messages=[
                    {"role": "system", "content": "You are an expert analyst specializing in healthcare and travel nursing. Provide accurate, detailed analysis in the requested JSON format."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.settings.llm_config.max_tokens,
                temperature=self.settings.llm_config.temperature,
                timeout=self.settings.llm_config.timeout
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            self.logger.error(f"LLM API call failed for {analysis_type}: {str(e)}")
            raise
    
    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """Parse and validate LLM response."""
        
        try:
            # Clean up response
            response = response.strip()
            
            # Remove code block markers if present
            if response.startswith("```json"):
                response = response[7:-3]
            elif response.startswith("```"):
                response = response[3:-3]
            
            # Parse JSON
            analysis = json.loads(response)
            
            # Validate required fields exist
            if not isinstance(analysis, dict):
                raise ValueError("Response is not a valid JSON object")
            
            return analysis
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse LLM response as JSON: {str(e)}")
            self.logger.debug(f"Raw response: {response}")
            raise ValueError(f"Invalid JSON response: {str(e)}")
        except Exception as e:
            self.logger.error(f"Error parsing LLM response: {str(e)}")
            raise
    
    def _get_fallback_hospital_analysis(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get fallback analysis for hospital when LLM fails."""
        
        # Simple rule-based fallback
        total_score = raw_data.get('total_score', 50)
        review_count = len(raw_data.get('reviews', []))
        
        # Estimate rating based on available data
        if total_score:
            rating = min(10, max(1, (total_score / 10)))
        else:
            rating = 5
        
        return {
            "overall_rating": rating,
            "positive_aspects": ["Data extraction successful"],
            "negative_aspects": ["Limited analysis due to LLM unavailability"],
            "recommendation": "Please review the raw data for detailed insights.",
            "key_themes": ["Hospital review data"],
            "confidence_score": 0.3,
            "summary": f"Basic analysis of {raw_data.get('hospital_name', 'hospital')} with {review_count} reviews.",
            "error": "LLM analysis failed, showing basic metrics only"
        }
    
    def _get_fallback_blog_analysis(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get fallback analysis for blog when LLM fails."""
        
        content_length = len(raw_data.get('content', ''))
        comment_count = len(raw_data.get('comments', []))
        
        return {
            "sentiment": "neutral",
            "rating": 5,
            "summary": f"Blog post with {content_length} characters and {comment_count} comments.",
            "positive_points": ["Content successfully extracted"],
            "complaints": ["LLM analysis unavailable"],
            "recommendations": ["Review raw content for insights"],
            "key_insights": ["Basic content metrics available"],
            "confidence_score": 0.2,
            "error": "LLM analysis failed, showing basic metrics only"
        }
    
    def _get_fallback_general_analysis(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get fallback analysis for general content when LLM fails."""
        
        content_length = len(raw_data.get('content', ''))
        
        return {
            "relevance_score": 0.5,
            "sentiment": "neutral", 
            "summary": f"General content with {content_length} characters extracted.",
            "key_points": ["Content extraction successful"],
            "confidence_score": 0.2,
            "topics": ["General content"],
            "error": "LLM analysis failed, showing basic metrics only"
        }
