#!/usr/bin/env python3
"""
Test script for the updated ShinyFullLoader with native ComfyUI API
"""

import sys
import logging
from pathlib import Path

# Add the current directory to sys.path to allow importing the module
sys.path.insert(0, str(Path(__file__).parent))

def test_import():
    """Test if the module can be imported successfully"""
    try:
        from shiny_full_loader import ShinyFullLoader, _queue_next_api
        print("✓ Import successful")
        return True
    except ImportError as e:
        print(f"✗ Import failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Import error: {e}")
        return False

def test_node_structure():
    """Test if the node has the correct structure"""
    try:
        from shiny_full_loader import ShinyFullLoader
        
        # Check if the node has required attributes
        assert hasattr(ShinyFullLoader, 'INPUT_TYPES')
        assert hasattr(ShinyFullLoader, 'RETURN_TYPES')
        assert hasattr(ShinyFullLoader, 'RETURN_NAMES')
        assert hasattr(ShinyFullLoader, 'process')
        
        # Test INPUT_TYPES structure
        input_types = ShinyFullLoader.INPUT_TYPES()
        required = input_types['required']
        
        # Check for new queue_front parameter
        assert 'queue_front' in required
        assert 'batch_mode' in required
        assert 'folder_path' in required
        
        print("✓ Node structure validation passed")
        return True
    except Exception as e:
        print(f"✗ Node structure validation failed: {e}")
        return False

def test_api_endpoints():
    """Test API endpoint definitions"""
    try:
        # This just checks if the module defines the endpoints without errors
        from shiny_full_loader import shiny_list_files, shiny_api_status
        print("✓ API endpoints defined successfully")
        return True
    except Exception as e:
        print(f"✗ API endpoint test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("Testing ShinyFullLoader updates...")
    print("-" * 40)
    
    tests = [
        test_import,
        test_node_structure,
        test_api_endpoints
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("-" * 40)
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 All tests passed! The ShinyFullLoader update is ready.")
        return True
    else:
        print("❌ Some tests failed. Please review the code.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)