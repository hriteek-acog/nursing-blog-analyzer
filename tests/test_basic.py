#!/usr/bin/env python3
"""
Simple test script for the Nursing Blog Analyzer package.
"""

import sys
import os

# Add the package to the path for testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

def test_imports():
    """Test that all modules can be imported."""
    
    print("Testing imports...")
    
    try:
        from nursing_blog_analyzer import NursingBlogAnalyzer
        print("✅ Core analyzer imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import core analyzer: {e}")
        return False
    
    try:
        from nursing_blog_analyzer.config import Settings
        print("✅ Settings imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import settings: {e}")
        return False
    
    try:
        from nursing_blog_analyzer.extractors import TravelNursingCentralExtractor, AllNursesExtractor
        print("✅ Extractors imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import extractors: {e}")
        return False
    
    try:
        from nursing_blog_analyzer.utils import validate_url, clean_text
        print("✅ Utils imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import utils: {e}")
        return False
    
    return True

def test_basic_functionality():
    """Test basic functionality."""
    
    print("\\nTesting basic functionality...")
    
    try:
        from nursing_blog_analyzer.config import Settings
        from nursing_blog_analyzer.utils import validate_url
        
        # Test settings
        settings = Settings()
        print(f"✅ Settings initialized (configured: {settings.is_configured()})")
        
        # Test URL validation
        assert validate_url("https://travelnursingcentral.com/test") == True
        assert validate_url("invalid-url") == False
        print("✅ URL validation works")
        
        # Test extractor selection
        from nursing_blog_analyzer.extractors import TravelNursingCentralExtractor, AllNursesExtractor
        
        tnc_extractor = TravelNursingCentralExtractor()
        an_extractor = AllNursesExtractor()
        
        assert tnc_extractor.can_handle("https://travelnursingcentral.com/test") == True
        assert an_extractor.can_handle("https://allnurses.com/test") == True
        print("✅ Extractor selection works")
        
        return True
        
    except Exception as e:
        print(f"❌ Basic functionality test failed: {e}")
        return False

def test_cli_help():
    """Test CLI help command."""
    
    print("\\nTesting CLI...")
    
    try:
        import subprocess
        result = subprocess.run([
            sys.executable, "-m", "nursing_blog_analyzer.cli", "--help"
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("✅ CLI help command works")
            return True
        else:
            print(f"❌ CLI help failed with return code {result.returncode}")
            print(f"stderr: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ CLI test failed: {e}")
        return False

def main():
    """Run all tests."""
    
    print("🧪 Nursing Blog Analyzer Test Suite")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_basic_functionality,
        # test_cli_help,  # Skip CLI test for now due to dependencies
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                print(f"❌ {test.__name__} failed")
        except Exception as e:
            print(f"❌ {test.__name__} failed with exception: {e}")
    
    print(f"\\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed!")
        return 0
    else:
        print("💥 Some tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())
