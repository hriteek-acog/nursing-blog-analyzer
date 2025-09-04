# Configuration Guide for Nursing Blog Analyzer

This document explains how to configure LLM credentials for the Nursing Blog Analyzer package.

## Option 1: Interactive Configuration (Recommended)

The easiest way to configure the package is using the interactive configuration command:

```bash
nursing-analyzer configure
```

or if running from source:

```bash
python -m nursing_blog_analyzer configure
```

This will prompt you for:
- LLM Provider (azure_openai or openai)
- API credentials
- Model settings

Example session:
```
🏥 Nursing Blog Analyzer Configuration

Choose LLM provider [azure_openai/openai]: azure_openai

Azure OpenAI Configuration
Azure OpenAI Endpoint: https://your-resource.openai.azure.com/
Azure OpenAI API Key: [your-api-key]
API Version (2024-04-01-preview): 2024-04-01-preview
Deployment Name (gpt-4o): gpt-4o
✅ Configuration saved successfully!
```

## Option 2: Environment Variables

You can set environment variables before running the tool:

### For Azure OpenAI:
```bash
export AZURE_ENDPOINT="https://your-resource.openai.azure.com/"
export AZURE_API_KEY="your-api-key-here"
export AZURE_API_VERSION="2024-04-01-preview"
export AZURE_DEPLOYMENT_NAME="gpt-4o"
```

### For OpenAI:
```bash
export OPENAI_API_KEY="your-openai-api-key"
export OPENAI_MODEL="gpt-4"
```

## Option 3: .env File

Create a `.env` file in your working directory:

```bash
# Azure OpenAI Configuration
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_API_KEY=your-api-key-here
AZURE_API_VERSION=2024-04-01-preview
AZURE_DEPLOYMENT_NAME=gpt-4o

# Optional settings
MAX_CONCURRENT_REQUESTS=5
REQUEST_DELAY=1.0
RETRY_ATTEMPTS=3
LOG_LEVEL=INFO
```

## Testing Configuration

After configuring, test with a sample URL:

```bash
nursing-analyzer analyze-blog --url "https://allnurses.com/cedars-sinai-new-grad-rn-fall-t768936/"
```

## Configuration Priority

The package uses credentials in this order:
1. Interactive configuration file (~/.nursing_analyzer_config.json)
2. Environment variables
3. .env file in current directory
4. Fallback analysis (basic metrics without LLM)

## Troubleshooting

### Error: "LLM not configured"
- Run `nursing-analyzer configure` to set up credentials
- Check your API key and endpoint are correct
- Verify you have sufficient API quota

### Error: "Invalid API key"
- Verify your API key is correct and has access
- Check that your endpoint URL is properly formatted
- Ensure your deployment name matches your Azure OpenAI deployment

### Error: "Rate limit exceeded"
- The package will automatically retry with exponential backoff
- Consider reducing MAX_CONCURRENT_REQUESTS in settings

## Getting API Credentials

### Azure OpenAI
1. Go to Azure Portal
2. Navigate to your Azure OpenAI resource
3. Copy the endpoint and API key from "Keys and Endpoint"
4. Note your deployment name from "Model deployments"

### OpenAI
1. Go to platform.openai.com
2. Navigate to API Keys section
3. Create a new API key
4. Copy the key (starts with sk-)

## Example Usage After Configuration

```bash
# Analyze a single blog post
nursing-analyzer analyze-blog --url "https://allnurses.com/sample-post/"

# Analyze a hospital review
nursing-analyzer analyze-hospital --url "https://travelnursingcentral.com/hospital/123"

# Batch analyze multiple URLs
nursing-analyzer batch-analyze --file urls.txt --output results.json

# Interactive mode
nursing-analyzer interactive
```
