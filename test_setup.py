#!/usr/bin/env python3
"""
Test script to verify all dependencies work correctly
"""

import importlib
import sys

def check_imports():
    required_packages = [
        "fastapi",
        "uvicorn", 
        "crewai",
        "langchain_openai",
        "langchain_google_genai", 
        "langchain_anthropic",
        "openai",
        "anthropic",
        "google.generativeai",
        "pydantic"
    ]
    
    print("🔍 Checking imports...")
    all_ok = True
    
    for package in required_packages:
        try:
            importlib.import_module(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError as e:
            print(f"❌ {package}: {e}")
            all_ok = False
    
    return all_ok

def check_env_vars():
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    print("\n🔍 Checking environment variables...")
    
    provider = os.getenv("LLM_PROVIDER", "openai")
    model = os.getenv("LLM_MODEL", "gpt-4")
    
    print(f"Provider: {provider}")
    print(f"Model: {model}")
    
    # Check for provider-specific API keys
    if provider == "openai":
        key = os.getenv("OPENAI_API_KEY")
        if not key or key.startswith("sk-"):
            print("❌ OPENAI_API_KEY not properly set")
            return False
        print("✅ OPENAI_API_KEY is set")
    
    return True

if __name__ == "__main__":
    print("🚀 Testing Coding Crew API Setup...\n")
    
    imports_ok = check_imports()
    env_ok = check_env_vars()
    
    if imports_ok and env_ok:
        print("\n🎉 All checks passed! Setup is correct.")
        sys.exit(0)
    else:
        print("\n❌ Some checks failed. Please fix the issues above.")
        sys.exit(1)