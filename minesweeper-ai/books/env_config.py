"""
Environment Configuration - Load API key from .env file
"""

import os
from typing import Optional
from dotenv import load_dotenv

def load_api_key() -> Optional[str]:
    """
    Load OpenAI API key from .env file or environment variable
    Returns None if not found
    """
    
    # Try to load from .env file first
    try:
        # Try python-dotenv if available
        try:
            load_dotenv()
            print("✅ Loaded .env file using python-dotenv")
        except ImportError:
            # Manual .env file loading if python-dotenv not available
            env_path = '.env'
            if os.path.exists(env_path):
                with open(env_path, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, value = line.split('=', 1)
                            # Remove quotes if present
                            value = value.strip().strip('"').strip("'")
                            os.environ[key.strip()] = value
                print("✅ Loaded .env file manually")
            else:
                print("ℹ️ No .env file found")
    
    except Exception as e:
        print(f"⚠️ Error loading .env file: {e}")
    
    # Get API key from environment
    api_key = os.getenv('OPENAI_API_KEY')
    
    if api_key:
        print("✅ OpenAI API key loaded successfully")
        return api_key
    else:
        print("❌ OpenAI API key not found!")
        print("📝 Please create a .env file with:")
        print("   OPENAI_API_KEY=your-actual-api-key-here")
        return None

def setup_environment() -> dict:
    """
    Setup environment and return configuration
    """
    config = {}
    
    # Load API key
    api_key = load_api_key()
    config['openai_api_key'] = api_key
    config['has_api_key'] = api_key is not None
    
    # Other optional configurations
    config['openai_model'] = os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
    config['debug_mode'] = os.getenv('DEBUG', 'false').lower() == 'true'
    config['user_name'] = os.getenv('USER_NAME', 'Player')
    
    return config

def create_env_file_template():
    """
    Create a template .env file if it doesn't exist
    """
    env_template = """# Minesweeper AI Configuration
# Get your API key from: https://platform.openai.com/api-keys

OPENAI_API_KEY=your-openai-api-key-here

# Optional settings
OPENAI_MODEL=gpt-4o-mini
DEBUG=false
USER_NAME=Player

# Instructions:
# 1. Replace 'your-openai-api-key-here' with your actual OpenAI API key
# 2. Save this file
# 3. Run the game again
"""

    if not os.path.exists('.env'):
        with open('.env', 'w') as f:
            f.write(env_template)
        print("📝 Created .env template file")
        print("👉 Please edit .env and add your OpenAI API key")
        return True
    return False

# Example usage and testing
if __name__ == "__main__":
    print("🔧 Environment Configuration Test")
    print("=" * 40)

    print()
    
    # Test loading
    config = setup_environment()
    
    print("Configuration loaded:")
    for key, value in config.items():
        if 'openai_api_key' in key.lower() and value:
            # Don't print the full API key for security
            masked_key = value[:8] + "..." + value[-4:] if len(value) > 12 else "***"
            print(f"  {key}: {masked_key}")
        else:
            print(f"  {key}: {value}")
    
    if config['has_api_key']:
        print("\n✅ Ready to run AI Minesweeper!")
    else:
        print("\n❌ Please add your OpenAI API key to .env file")
