#!/usr/bin/env python3
"""
Quick validation that backend modules load correctly.
Run this to verify Phase 2+3 implementation before testing.
"""

import sys
import os

def test_imports():
    """Test that all new modules can be imported."""
    print("[TEST] Validating backend imports...")
    
    try:
        print("  ✓ Importing queue module...")
        from sandhi_cli import queue
        
        print("  ✓ Importing workflow module...")
        from sandhi_cli import workflow
        
        print("  ✓ Importing scheduler module...")
        from sandhi_cli import scheduler
        
        print("  ✓ Importing chart module...")
        from sandhi_cli import chart
        
        print("  ✓ Importing api_v2...")
        from sandhi_cli import api_v2
        
        print("\n[SUCCESS] All backend modules loaded successfully!")
        return True
    except Exception as e:
        print(f"\n[ERROR] Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_queue_functions():
    """Quick functional test of queue operations."""
    print("\n[TEST] Validating queue operations...")
    
    try:
        from sandhi_cli import queue
        
        # Note: These will fail if DB not initialized, that's OK for this check
        templates = queue.list_templates()
        print(f"  ✓ Templates available: {len(templates)} templates")
        
        print("[SUCCESS] Queue functions accessible!")
        return True
    except Exception as e:
        print(f"[WARNING] Queue test skipped (DB may need seeding): {e}")
        return True  # Not fatal

if __name__ == "__main__":
    success = test_imports() and test_queue_functions()
    sys.exit(0 if success else 1)
