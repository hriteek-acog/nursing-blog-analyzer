"""Configuration management for Nursing Blog Analyzer."""

import os
import json
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass, asdict
from dotenv import load_dotenv

@dataclass
class LLMConfig:
    """LLM configuration dataclass."""
    provider: str = "azure_openai"  # azure_openai, openai
    
    # Azure OpenAI settings
    azure_endpoint: Optional[str] = None
    azure_api_key: Optional[str] = None
    azure_api_version: str = "2024-04-01-preview"
    azure_deployment_name: str = "gpt-4o"
    
    # OpenAI settings
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4"
    
    # General settings
    max_tokens: int = 2000
    temperature: float = 0.1
    timeout: int = 60

@dataclass  
class AppConfig:
    """Application configuration."""
    max_concurrent_requests: int = 5
    request_delay: float = 1.0
    retry_attempts: int = 3
    output_dir: str = "output"
    log_level: str = "INFO"

class Settings:
    """Settings manager for the application."""
    
    def __init__(self):
        self.config_dir = Path.home() / ".nursing_analyzer"
        self.config_file = self.config_dir / "config.json"
        self.config_dir.mkdir(exist_ok=True)
        
        # Load environment variables
        load_dotenv()
        
        self.llm_config = LLMConfig()
        self.app_config = AppConfig()
        
        # Load existing config
        self.load()
        
        # Override with environment variables
        self._load_from_env()
    
    def _load_from_env(self):
        """Load configuration from environment variables."""
        
        # Azure OpenAI
        if os.getenv("AZURE_ENDPOINT"):
            self.llm_config.azure_endpoint = os.getenv("AZURE_ENDPOINT")
            self.llm_config.provider = "azure_openai"
        
        if os.getenv("AZURE_API_KEY"):
            self.llm_config.azure_api_key = os.getenv("AZURE_API_KEY")
            
        if os.getenv("AZURE_API_VERSION"):
            self.llm_config.azure_api_version = os.getenv("AZURE_API_VERSION")
            
        if os.getenv("AZURE_DEPLOYMENT_NAME"):
            self.llm_config.azure_deployment_name = os.getenv("AZURE_DEPLOYMENT_NAME")
        
        # OpenAI
        if os.getenv("OPENAI_API_KEY"):
            self.llm_config.openai_api_key = os.getenv("OPENAI_API_KEY")
            if not self.llm_config.azure_api_key:  # Only set as default if no Azure config
                self.llm_config.provider = "openai"
                
        if os.getenv("OPENAI_MODEL"):
            self.llm_config.openai_model = os.getenv("OPENAI_MODEL")
    
    def load(self):
        """Load configuration from file."""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                
                # Update LLM config
                llm_data = data.get('llm_config', {})
                for key, value in llm_data.items():
                    if hasattr(self.llm_config, key):
                        setattr(self.llm_config, key, value)
                
                # Update app config
                app_data = data.get('app_config', {})
                for key, value in app_data.items():
                    if hasattr(self.app_config, key):
                        setattr(self.app_config, key, value)
                        
            except Exception as e:
                print(f"Warning: Could not load config file: {e}")
    
    def save(self):
        """Save configuration to file."""
        try:
            config_data = {
                'llm_config': asdict(self.llm_config),
                'app_config': asdict(self.app_config)
            }
            
            with open(self.config_file, 'w') as f:
                json.dump(config_data, f, indent=2)
                
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def is_configured(self) -> bool:
        """Check if LLM is properly configured."""
        if self.llm_config.provider == "azure_openai":
            return bool(
                self.llm_config.azure_endpoint and 
                self.llm_config.azure_api_key
            )
        elif self.llm_config.provider == "openai":
            return bool(self.llm_config.openai_api_key)
        
        return False
    
    def update_azure_config(self, endpoint: str, api_key: str, api_version: str, deployment: str):
        """Update Azure OpenAI configuration."""
        self.llm_config.provider = "azure_openai"
        self.llm_config.azure_endpoint = endpoint
        self.llm_config.azure_api_key = api_key
        self.llm_config.azure_api_version = api_version
        self.llm_config.azure_deployment_name = deployment
    
    def update_openai_config(self, api_key: str, model: str):
        """Update OpenAI configuration."""
        self.llm_config.provider = "openai"
        self.llm_config.openai_api_key = api_key
        self.llm_config.openai_model = model
    
    def get_llm_client_kwargs(self) -> Dict[str, Any]:
        """Get kwargs for initializing LLM client."""
        if self.llm_config.provider == "azure_openai":
            return {
                'azure_endpoint': self.llm_config.azure_endpoint,
                'api_key': self.llm_config.azure_api_key,
                'api_version': self.llm_config.azure_api_version,
            }
        elif self.llm_config.provider == "openai":
            return {
                'api_key': self.llm_config.openai_api_key,
            }
        
        return {}
    
    def get_model_name(self) -> str:
        """Get the model name for LLM requests."""
        if self.llm_config.provider == "azure_openai":
            return self.llm_config.azure_deployment_name
        elif self.llm_config.provider == "openai":
            return self.llm_config.openai_model
        
        return "gpt-4"
