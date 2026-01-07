"""
Text to Image AI Agent
A Flask-based web application that generates images from text prompts
using Pollinations AI (free) and Hugging Face APIs.
"""

import os
import io
import base64
import requests
import uuid
import urllib.parse
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory
from PIL import Image
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration
GENERATED_IMAGES_DIR = 'generated_images'
os.makedirs(GENERATED_IMAGES_DIR, exist_ok=True)

# API Configuration - Set your Hugging Face API key here or use environment variable
HUGGINGFACE_API_KEY = os.environ.get('HUGGINGFACE_API_KEY', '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')


class ImageGenerator:
    """
    Image Generator class that supports Pollinations AI and Hugging Face APIs
    """
    
    def __init__(self):
        self.providers = {
            'pollinations': self._generate_pollinations,
            'huggingface': self._generate_huggingface
        }
    
    def generate(self, prompt, provider='pollinations', **kwargs):
        """
        Generate an image from a text prompt using the specified provider
        
        Args:
            prompt: Text description of the image to generate
            provider: AI provider to use ('pollinations' or 'huggingface')
            **kwargs: Additional parameters (width, height, steps, etc.)
        
        Returns:
            Dictionary containing image data and metadata
        """
        if provider not in self.providers:
            raise ValueError(f"Unknown provider: {provider}. Available: {list(self.providers.keys())}")
        
        logger.info(f"Generating image with {provider}: {prompt[:50]}...")
        return self.providers[provider](prompt, **kwargs)
    
    def _generate_pollinations(self, prompt, **kwargs):
        """
        Generate image using Pollinations AI (Free, no API key required)
        
        Pollinations AI is a free service that provides access to various
        open-source image generation models including Stable Diffusion.
        """
        # URL encode the prompt for the API
        encoded_prompt = urllib.parse.quote(prompt)
        
        # Get dimensions from kwargs or use defaults
        width = kwargs.get('width', 1024)
        height = kwargs.get('height', 1024)
        seed = kwargs.get('seed', None)
        
        # Build the Pollinations API URL
        url = f"https://image.pollinations.ai/prompt/{encoded_prompt}"
        params = {
            'width': width,
            'height': height,
            'nologo': 'true',
            'nofeed': 'true'
        }
        
        # Add seed for reproducibility if provided
        if seed:
            params['seed'] = seed
        
        try:
            logger.info(f"Calling Pollinations AI API...")
            response = requests.get(url, params=params, timeout=120)
            response.raise_for_status()
            
            # Open the image from response content
            image = Image.open(io.BytesIO(response.content))
            
            # Convert to RGB if necessary (handles RGBA images)
            if image.mode in ('RGBA', 'LA', 'P'):
                image = image.convert('RGB')
            
            return self._save_image(image, prompt, 'pollinations')
            
        except requests.exceptions.Timeout:
            logger.error("Pollinations API timeout")
            raise Exception("Image generation timed out. Please try again.")
        except requests.exceptions.RequestException as e:
            logger.error(f"Pollinations API error: {e}")
            raise Exception(f"Failed to generate image: {str(e)}")
    
    def _generate_huggingface(self, prompt, **kwargs):
        """
        Generate image using Hugging Face Inference API
        
        Uses Stable Diffusion XL model by default, but can be configured
        to use other models available on Hugging Face.
        """
        # Model to use - SDXL is high quality
        model = kwargs.get('model', 'stabilityai/stable-diffusion-xl-base-1.0')
        
        # Alternative models you can try:
        # - 'runwayml/stable-diffusion-v1-5' (faster, good quality)
        # - 'CompVis/stable-diffusion-v1-4' (classic SD)
        # - 'prompthero/openjourney' (Midjourney-like style)
        
        API_URL = f"https://api-inference.huggingface.co/models/{model}"
        
        headers = {
            "Authorization": f"Bearer {HUGGINGFACE_API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Build the request payload
        payload = {
            "inputs": prompt,
            "parameters": {
                "num_inference_steps": kwargs.get('steps', 30),
                "guidance_scale": kwargs.get('guidance_scale', 7.5),
                "width": kwargs.get('width', 1024),
                "height": kwargs.get('height', 1024),
            },
            "options": {
                "wait_for_model": True,
                "use_cache": False
            }
        }
        
        try:
            logger.info(f"Calling Hugging Face API with model: {model}")
            response = requests.post(API_URL, headers=headers, json=payload, timeout=180)
            
            # Check for specific error responses
            if response.status_code == 401:
                raise Exception("Invalid Hugging Face API key. Please check your API key.")
            elif response.status_code == 503:
                # Model is loading
                raise Exception("Model is loading. Please try again in a few seconds.")
            elif response.status_code == 500:
                error_msg = response.json().get('error', 'Server error')
                raise Exception(f"Hugging Face server error: {error_msg}")
            
            response.raise_for_status()
            
            # Open the image from response content
            image = Image.open(io.BytesIO(response.content))
            
            return self._save_image(image, prompt, 'huggingface')
            
        except requests.exceptions.Timeout:
            logger.error("Hugging Face API timeout")
            raise Exception("Image generation timed out. Please try again.")
        except requests.exceptions.RequestException as e:
            logger.error(f"Hugging Face API error: {e}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_detail = e.response.json().get('error', str(e))
                    raise Exception(f"Hugging Face API error: {error_detail}")
                except:
                    pass
            raise Exception(f"Failed to generate image: {str(e)}")
    
    def _save_image(self, image, prompt, provider):
        """
        Save the generated image and return file information
        
        Args:
            image: PIL Image object
            prompt: Original text prompt
            provider: Name of the AI provider used
        
        Returns:
            Dictionary with image metadata and base64 encoded image
        """
        # Generate unique filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        filename = f"generated_{timestamp}_{unique_id}.png"
        filepath = os.path.join(GENERATED_IMAGES_DIR, filename)
        
        # Save the image as PNG
        image.save(filepath, 'PNG', quality=95)
        logger.info(f"Image saved: {filepath}")
        
        # Convert to base64 for preview in browser
        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        base64_image = base64.b64encode(buffered.getvalue()).decode('utf-8')
        
        return {
            'filename': filename,
            'filepath': filepath,
            'base64': base64_image,
            'prompt': prompt,
            'provider': provider,
            'timestamp': timestamp,
            'size': image.size
        }


# Initialize the image generator
image_generator = ImageGenerator()


# ==================== ROUTES ====================

@app.route('/')
def index():
    """Render the main page"""
    return render_template('index.html')


@app.route('/generate', methods=['POST'])
def generate_image():
    """
    API endpoint to generate an image from text
    
    Request JSON:
        - prompt (required): Text description of the image
        - provider (optional): 'pollinations' or 'huggingface' (default: pollinations)
        - width (optional): Image width in pixels (default: 1024)
        - height (optional): Image height in pixels (default: 1024)
        - steps (optional): Number of inference steps (default: 30)
        - guidance_scale (optional): How closely to follow the prompt (default: 7.5)
    
    Returns:
        JSON response with image data or error message
    """
    try:
        data = request.get_json()
        
        # Validate request
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        if 'prompt' not in data:
            return jsonify({'error': 'No prompt provided'}), 400
        
        prompt = data['prompt'].strip()
        if not prompt:
            return jsonify({'error': 'Empty prompt'}), 400
        
        if len(prompt) > 1000:
            return jsonify({'error': 'Prompt too long (max 1000 characters)'}), 400
        
        # Get optional parameters with defaults
        provider = data.get('provider', 'pollinations')
        width = min(int(data.get('width', 1024)), 1536)  # Max 1536
        height = min(int(data.get('height', 1024)), 1536)  # Max 1536
        steps = min(int(data.get('steps', 30)), 50)  # Max 50 steps
        guidance_scale = float(data.get('guidance_scale', 7.5))
        
        # Validate provider
        if provider not in ['pollinations', 'huggingface']:
            return jsonify({'error': f'Invalid provider: {provider}'}), 400
        
        logger.info(f"Generate request - Provider: {provider}, Prompt: {prompt[:50]}...")
        
        # Generate the image
        result = image_generator.generate(
            prompt=prompt,
            provider=provider,
            width=width,
            height=height,
            steps=steps,
            guidance_scale=guidance_scale
        )
        
        return jsonify({
            'success': True,
            'message': 'Image generated successfully',
            'data': {
                'filename': result['filename'],
                'base64': result['base64'],
                'prompt': result['prompt'],
                'provider': result['provider'],
                'size': result['size']
            }
        })
        
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error generating image: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/download/<filename>')
def download_image(filename):
    """
    Download a generated image
    
    Args:
        filename: Name of the image file to download
    """
    try:
        # Security check - prevent directory traversal
        if '..' in filename or '/' in filename:
            return jsonify({'error': 'Invalid filename'}), 400
        
        return send_from_directory(
            GENERATED_IMAGES_DIR,
            filename,
            as_attachment=True,
            download_name=filename
        )
    except FileNotFoundError:
        return jsonify({'error': 'Image not found'}), 404


@app.route('/images/<filename>')
def serve_image(filename):
    """
    Serve a generated image for viewing
    
    Args:
        filename: Name of the image file to serve
    """
    try:
        # Security check
        if '..' in filename or '/' in filename:
            return jsonify({'error': 'Invalid filename'}), 400
        
        return send_from_directory(GENERATED_IMAGES_DIR, filename)
    except FileNotFoundError:
        return jsonify({'error': 'Image not found'}), 404


@app.route('/gallery')
def gallery():
    """
    Get list of all generated images
    
    Returns:
        JSON array of image objects with filename and creation time
    """
    try:
        images = []
        for filename in os.listdir(GENERATED_IMAGES_DIR):
            if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                filepath = os.path.join(GENERATED_IMAGES_DIR, filename)
                images.append({
                    'filename': filename,
                    'created': os.path.getctime(filepath),
                    'size': os.path.getsize(filepath)
                })
        
        # Sort by creation time (newest first)
        images.sort(key=lambda x: x['created'], reverse=True)
        
        return jsonify({'success': True, 'images': images})
        
    except Exception as e:
        logger.error(f"Error loading gallery: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/health')
def health_check():
    """Health check endpoint for monitoring"""
    return jsonify({
        'status': 'healthy',
        'service': 'Text to Image AI Agent',
        'providers': ['pollinations', 'huggingface']
    })


# ==================== MAIN ====================

if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("   Text to Image AI Agent")
    print("=" * 60)
    print("\n📍 Server starting...")
    print("🌐 Open http://localhost:5000 in your browser")
    print("\n📋 Available Providers:")
    print("   • Pollinations AI (Free - No API key needed)")
    print("   • Hugging Face (Requires API key)")
    print("\n💡 Set HUGGINGFACE_API_KEY environment variable for HF access")
    print("=" * 60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)