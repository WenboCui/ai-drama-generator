"""
Google Imagen API integration.
Provides both Mock mode (for development) and real Vertex AI Imagen 3.0 API.
"""
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import load_config, get_config_value


# =============================================================================
# MOCK MODE - generates placeholder images using PIL
# =============================================================================

def generate_mock_image(
    prompt: str,
    negative_prompt: str = "",
    width: int = 720,
    height: int = 1280,
    project_name: str = "",
    scene_number: int = 0,
    output_path: str = "",
    **kwargs
) -> dict[str, Any]:
    """
    Generate a mock placeholder image using PIL.
    Creates a gradient image with scene number and prompt text overlaid.
    Clearly labeled as "MOCK IMAGE".
    
    Args:
        prompt: The image prompt (used as label text)
        negative_prompt: Not used in mock mode
        width: Image width in pixels (default 720)
        height: Image height in pixels (default 1280, 9:16 portrait)
        project_name: Project name for display
        scene_number: Scene number for filename
        output_path: Path to save the image
    
    Returns:
        Dict with success, image_path, mock=True, error
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return {
            "success": False,
            "image_path": None,
            "mock": True,
            "error": "PIL (Pillow) not installed. Run: pip install Pillow"
        }
    
    print(f"  [MOCK] Generating scene {scene_number}...")
    
    # Create gradient background (dark blue to purple)
    img = Image.new("RGB", (width, height), color=(20, 20, 40))
    draw = ImageDraw.Draw(img)
    
    # Draw gradient bands
    for y in range(height):
        ratio = y / height
        r = int(20 + ratio * 60)
        g = int(20 + ratio * 20)
        b = int(40 + ratio * 100)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    
    # Draw decorative border
    border_color = (100, 100, 180)
    draw.rectangle([(0, 0), (width-1, height-1)], outline=border_color, width=4)
    
    # Draw MOCK label
    try:
        font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
        font_medium = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
    except Exception:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    # Background box for MOCK IMAGE text
    draw.rectangle([(width//2 - 180, 40), (width//2 + 180, 110)], fill=(180, 30, 30))
    draw.text((width//2, 75), "⚠️ MOCK IMAGE", font=font_large, fill=(255, 255, 255), anchor="mm")
    
    # Scene number badge
    scene_text = f"SCENE {scene_number}"
    draw.rectangle([(width//2 - 100, 130), (width//2 + 100, 175)], fill=(50, 50, 100))
    draw.text((width//2, 152), scene_text, font=font_medium, fill=(200, 200, 255), anchor="mm")
    
    # Horizontal divider
    draw.line([(40, 200), (width - 40, 200)], fill=(100, 100, 180), width=2)
    
    # Prompt label
    draw.text((width//2, 240), "Prompt:", font=font_medium, fill=(180, 180, 220), anchor="mm")
    
    # Truncate prompt for display
    display_prompt = prompt[:200] + "..." if len(prompt) > 200 else prompt
    # Word wrap prompt
    words = display_prompt.split()
    lines = []
    current_line = ""
    max_chars = 38
    for word in words:
        if len(current_line) + len(word) + 1 <= max_chars:
            current_line = (current_line + " " + word).strip()
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)
    
    y_offset = 280
    for line in lines[:8]:  # Max 8 lines
        draw.text((width//2, y_offset), line, font=font_small, fill=(220, 220, 255), anchor="mm")
        y_offset += 30
    
    # Project name
    if project_name:
        draw.text((width//2, height - 60), f"Project: {project_name}", font=font_small, fill=(120, 120, 180), anchor="mm")
    
    # Timestamp
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    draw.text((width//2, height - 30), f"Generated: {timestamp}", font=font_small, fill=(100, 100, 150), anchor="mm")
    
    # Save the image
    if output_path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, "PNG")
        print(f"  [MOCK] Saved: {output_path}")
        return {
            "success": True,
            "image_path": str(output_path),
            "mock": True,
            "error": None
        }
    else:
        return {
            "success": False,
            "image_path": None,
            "mock": True,
            "error": "No output_path provided"
        }


# =============================================================================
# REAL API MODE - Vertex AI Imagen 3.0
# =============================================================================

def generate_imagen_image(
    prompt: str,
    negative_prompt: str = "",
    width: int = 720,
    height: int = 1280,
    project_name: str = "",
    scene_number: int = 0,
    output_path: str = "",
    **kwargs
) -> dict[str, Any]:
    """
    Generate image using real Google Vertex AI Imagen 3.0 API.
    
    This function requires:
    - Google Cloud credentials configured (GOOGLE_APPLICATION_CREDENTIALS)
    - Vertex AI API enabled in the GCP project
    - imagen.api_key set in config.json (project ID for Vertex AI)
    
    Args:
        prompt: Image generation prompt
        negative_prompt: Things to avoid
        width: Image width in pixels
        height: Image height in pixels
        project_name: Project name (for logging)
        scene_number: Scene number
        output_path: Path to save the image
        **kwargs: Additional Imagen parameters (number_of_images, etc.)
    
    Returns:
        Dict with success, image_path, mock=False, error
    """
    try:
        import vertexai
        from vertexai.preview.vision_models import ImageGenerationModel
    except ImportError:
        return {
            "success": False,
            "image_path": None,
            "mock": False,
            "error": "google-cloud-aiplatform not installed. Run: pip install google-cloud-aiplatform"
        }
    
    config = load_config()
    api_key = get_config_value("imagen.api_key", "", config)
    location = get_config_value("imagen.location", "us-central1", config)
    
    if not api_key or api_key == "MOCK":
        return {
            "success": False,
            "image_path": None,
            "mock": False,
            "error": "Invalid imagen.api_key in config. Set a valid GCP project ID."
        }
    
    try:
        # Initialize Vertex AI with the project ID
        vertexai.init(project=api_key, location=location)
        
        # Load the Imagen model
        model = ImageGenerationModel.from_pretrained("imagegeneration@006")
        
        # Generate image(s)
        print(f"  [Imagen API] Generating scene {scene_number}...")
        number_of_images = kwargs.get("number_of_images", 1)
        
        response = model.generate_images(
            prompt=prompt,
            number_of_images=number_of_images,
            aspect_ratio=f"{width}:{height}",
            negative_prompt=negative_prompt if negative_prompt else None,
            **kwargs
        )
        
        # Save the generated image
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            if response.images:
                response.images[0].save(location=output_path)
                print(f"  [Imagen API] Saved: {output_path}")
                return {
                    "success": True,
                    "image_path": str(output_path),
                    "mock": False,
                    "error": None
                }
            else:
                return {
                    "success": False,
                    "image_path": None,
                    "mock": False,
                    "error": "No images returned from Imagen API"
                }
        else:
            return {
                "success": False,
                "image_path": None,
                "mock": False,
                "error": "No output_path provided"
            }
            
    except Exception as e:
        return {
            "success": False,
            "image_path": None,
            "mock": False,
            "error": str(e)
        }
