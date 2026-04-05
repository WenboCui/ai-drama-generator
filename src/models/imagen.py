"""
Google Imagen model interface.
Wrapper for image generation - supports Mock mode and real Vertex AI Imagen API.
"""
from typing import Any

from src.config import load_config, get_config_value


def is_mock_mode() -> bool:
    """Check if Imagen is in mock mode."""
    config = load_config()
    api_key = get_config_value("imagen.api_key", "MOCK", config)
    return api_key in ("", "MOCK", None)


def generate_image(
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
    Generate an image from text prompt.
    
    Args:
        prompt: Image generation prompt
        negative_prompt: Things to avoid
        width: Image width in pixels
        height: Image height in pixels
        project_name: Project name (for logging)
        scene_number: Scene number (for logging)
        output_path: Path to save the image
        **kwargs: Additional parameters
    
    Returns:
        Dict with:
            - success: bool
            - image_path: str (or None on failure)
            - mock: bool
            - error: str (or None)
    """
    if is_mock_mode():
        from src.models.google_imagen import generate_mock_image
        return generate_mock_image(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            project_name=project_name,
            scene_number=scene_number,
            output_path=output_path,
            **kwargs
        )
    else:
        from src.models.google_imagen import generate_imagen_image
        return generate_imagen_image(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            project_name=project_name,
            scene_number=scene_number,
            output_path=output_path,
            **kwargs
        )
