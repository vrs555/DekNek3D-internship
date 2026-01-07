# Text to Image AI Agent

A web-based AI application that generates images from text prompts using **Pollinations AI** (free) and **Hugging Face** APIs.

## Features

- 🎨 **Two AI Providers**: 
  - **Pollinations AI** - Free, no API key needed
  - **Hugging Face** - High quality, requires API key
- 🖼️ **Customizable Output**: Choose image dimensions (512px to 1024px)
- 💾 **Download & Copy**: Save images or copy to clipboard
- 📱 **Responsive Design**: Works on all devices
- ⚡ **Fast & Easy**: Simple, intuitive interface

## Quick Start

### 1. Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### 2. Installation

```bash
# Clone or create project directory
mkdir text-to-image-agent
cd text-to-image-agent

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt