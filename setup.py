#!/usr/bin/env python3
"""
Setup script for Violence Detection System
"""

import subprocess
import sys
import os

def install_requirements():
    """Install all required packages"""
    print("🔧 Installing required packages...")
    
    try:
        # Upgrade pip first
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        
        # Install requirements
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        
        print("✅ All packages installed successfully!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing packages: {e}")
        return False

def check_model_file():
    """Check if model file exists"""
    if os.path.exists('newmodel.h5'):
        print("✅ Model file 'newmodel.h5' found!")
        return True
    else:
        print("❌ Model file 'newmodel.h5' not found!")
        print("📁 Please place your model file in the current directory.")
        return False

def main():
    """Main setup function"""
    print("🚀 Violence Detection System Setup")
    print("=" * 50)
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required!")
        sys.exit(1)
    
    print(f"✅ Python {sys.version.split()[0]} detected")
    
    # Install packages
    if not install_requirements():
        print("❌ Setup failed!")
        sys.exit(1)
    
    # Check model file
    check_model_file()
    
    print("\n🎉 Setup complete!")
    print("📋 Next steps:")
    print("1. Make sure 'newmodel.h5' is in the current directory")
    print("2. Run: python violence_detection.py")
    print("3. Press 'q' to quit, 's' to save frames")

if __name__ == "__main__":
    main()
