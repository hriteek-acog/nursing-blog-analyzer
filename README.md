# Nursing Blog Analyzer

A comprehensive CLI tool for analyzing travel nursing blogs and hospital reviews from multiple sources including travelnursingcentral.com and allnurses.com.

## Features

- 📊 **Blog Analysis**: Extract insights from travel nursing blog posts and forum discussions
- 🏥 **Hospital Analysis**: Analyze hospital reviews and ratings from forum discussions
- 🤖 **LLM Integration**: Powered by Azure OpenAI for intelligent content analysis
- 📄 **Content Summaries**: Automatic summarization of blog posts and hospital discussions
- 🔧 **Multiple Sources**: Support for AllNurses.com, TravelNursingCentral.com, and TheGypsyNurse.com
- 📤 **Export Options**: JSON output for data integration
- ⚡ **Batch Processing**: Analyze multiple URLs simultaneously
- 🎨 **Rich Output**: Beautiful tables and formatted analysis results
- 🌐 **Dynamic Content**: Handles JavaScript-rendered pages with Brotli compression support

## 📦 Installation

### From PyPI (Coming Soon)
```bash
pip install nursing-blog-analyzer
```

### From Test PyPI (Current)
```bash
pip install -i https://test.pypi.org/simple/ nursing-blog-analyzer
```

### From GitHub (Development)
```bash
pip install git+https://github.com/hriteek-acog/nursing-blog-analyzer.git
```

### For Development
```bash
git clone https://github.com/hriteek-acog/nursing-blog-analyzer.git
cd nursing-blog-analyzer
make install-dev
```

## ⚙️ Configuration

### Method 1: Interactive Configuration
```bash
nursing-analyzer configure
```

### Method 2: Environment Variables
```bash
# For Azure OpenAI
export AZURE_ENDPOINT="https://your-endpoint.openai.azure.com/"
export AZURE_API_KEY="your-api-key"
export AZURE_API_VERSION="2024-04-01-preview"
export AZURE_DEPLOYMENT_NAME="gpt-4o"

# OR for OpenAI
export OPENAI_API_KEY="your-openai-api-key"
export OPENAI_MODEL="gpt-4"
```

### Method 3: .env File
```bash
cp .env.example .env
# Edit .env with your credentials
```

## 🎮 Usage

### Interactive Mode (Recommended)
```bash
nursing-analyzer
```

### Direct Commands

#### Hospital Analysis
```bash
nursing-analyzer analyze-hospital --url "https://travelnursingcentral.com/hospital/123"
```

#### Blog Analysis
```bash
nursing-analyzer analyze-blog --url "https://allnurses.com/some-blog-post"
```

#### Batch Analysis
```bash
nursing-analyzer batch-analyze --file urls.txt --output results.json --type auto
```

### Programmatic Usage
```python
import asyncio
from nursing_blog_analyzer import NursingBlogAnalyzer
from nursing_blog_analyzer.config import Settings

async def analyze_content():
    settings = Settings()
    analyzer = NursingBlogAnalyzer(settings)
    
    # Analyze hospital
    hospital_result = await analyzer.analyze_hospital(
        "https://travelnursingcentral.com/hospital/123"
    )
    print(f"Hospital rating: {hospital_result['summary']['overall_rating']}/10")
    
    # Analyze blog
    blog_result = await analyzer.analyze_blog(
        "https://allnurses.com/blog-post"
    )
    print(f"Blog sentiment: {blog_result['summary']['sentiment']}")

asyncio.run(analyze_content())
```

## 📋 Output Examples

### Hospital Analysis Output
```json
{
  "url": "https://travelnursingcentral.com/hospital/123",
  "source": "travelnursingcentral.com",
  "content_type": "hospital_review",
  "summary": {
    "hospital_name": "General Hospital",
    "overall_rating": 7.5,
    "total_score": 75.2,
    "review_count": 12,
    "positive_aspects": [
      "Excellent staff support",
      "Great location",
      "Modern equipment"
    ],
    "negative_aspects": [
      "Limited parking",
      "High patient ratios"
    ],
    "recommendation": "Recommended for experienced travel nurses",
    "key_themes": ["teamwork", "patient care", "technology"],
    "housing_options": 3
  },
  "llm_analysis": {
    "confidence_score": 0.85,
    "detailed_analysis": { ... }
  }
}
```

### Blog Analysis Output
```json
{
  "url": "https://allnurses.com/blog-post",
  "source": "allnurses.com", 
  "content_type": "blog_post",
  "summary": {
    "title": "My First Travel Assignment Experience",
    "sentiment": "positive",
    "rating": 8,
    "summary_text": "Overall positive experience with great learning opportunities",
    "positive_points": [
      "High pay rates",
      "Flexible scheduling", 
      "Great team"
    ],
    "complaints": [
      "Housing issues",
      "Orientation too short"
    ],
    "key_insights": [
      "Research housing options beforehand",
      "Ask about orientation length"
    ],
    "comment_count": 15,
    "engagement_metrics": {
      "likes": 23,
      "comments": 15
    }
  }
}
```

## 🌐 Supported Sources

### TravelNursingCentral.com
- ✅ Hospital review pages with detailed ratings
- ✅ Scoring and ranking extraction
- ✅ Individual review comments with departments
- ✅ Housing information and ratings
- ✅ Comprehensive hospital analytics

### AllNurses.com  
- ✅ Forum threads and discussions
- ✅ Blog posts and articles
- ✅ Comment analysis with voting metrics
- ✅ User engagement data
- ✅ Author and timestamp information

## 🔧 Advanced Features

### Batch Processing
Create a file with URLs (one per line):
```
https://travelnursingcentral.com/hospital/1
https://allnurses.com/blog/travel-nursing-tips
https://travelnursingcentral.com/hospital/2
```

Then run:
```bash
nursing-analyzer batch-analyze --file urls.txt --max-concurrent 5 --output results.json
```

### Content Type Detection
The analyzer automatically detects content types:
- 🏥 Hospital reviews
- 📝 Blog posts  
- 💬 Forum discussions
- 📰 Articles
- 🔍 General content

### Error Handling
- ⚡ Automatic retries for network issues
- 🔄 Fallback analysis when LLM is unavailable
- 📝 Detailed error logging
- 🛡️ Graceful degradation

## 📊 Output Formats

- **JSON**: Structured data for programmatic use
- **Table**: Human-readable console output
- **CSV**: Batch analysis summaries

## 🚀 Quick Start

1. **Install the package:**
   ```bash
   pip install nursing-blog-analyzer
   ```

2. **Configure your LLM:**
   ```bash
   nursing-analyzer configure
   ```

3. **Start analyzing:**
   ```bash
   nursing-analyzer
   ```

## 🛠️ Development & Testing

### Build, Install, and Test Locally

```bash
# Build the package (creates dist/)
make build

# Install the package locally from dist/
make install

# Run all tests (requires pytest)
make test

# Clean build artifacts
make clean
```

## 🔍 Analysis Features

### Hospital Reviews
- Overall rating calculation (1-10 scale)
- Positive/negative aspect extraction
- Key themes identification
- Housing information analysis
- Department-specific feedback
- Recommendation generation

### Blog Posts
- Sentiment analysis (positive/negative/neutral)
- Key insight extraction
- Complaint identification
- Recommendation extraction
- Target audience assessment
- Geographic relevance

### Comments & Engagement
- Upvote/downvote analysis (AllNurses)
- Author credibility assessment
- Engagement metrics
- Comment sentiment trends
- Community response analysis

## 🤝 Contributing

Contributions are welcome! Please see [DEVELOPMENT.md](DEVELOPMENT.md) for setup instructions.

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

## 🆘 Support

- 📧 Issues: [GitHub Issues](https://github.com/hriteek-acog/nursing-blog-analyzer/issues)
- 📚 Documentation: [Full Documentation](https://github.com/hriteek-acog/nursing-blog-analyzer)
- 💬 Discussions: [GitHub Discussions](https://github.com/hriteek-acog/nursing-blog-analyzer/discussions)
