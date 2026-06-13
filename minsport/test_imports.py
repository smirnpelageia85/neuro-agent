#!/usr/bin/env python
import sys
print("Python version:", sys.version)
print("Python executable:", sys.executable)

try:
    import yaml
    print("✓ yaml imported")
except ImportError as e:
    print("✗ yaml import failed:", e)

try:
    import requests
    print("✓ requests imported")
except ImportError as e:
    print("✗ requests import failed:", e)

try:
    import reportlab
    print("✓ reportlab imported")
except ImportError as e:
    print("✗ reportlab import failed:", e)

print("\nAttempting to run main_agent...")
try:
    from config import load_config
    print("✓ config loaded")
except Exception as e:
    print("✗ config load failed:", e)
    import traceback
    traceback.print_exc()
