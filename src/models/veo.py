"""
Google Veo 3.1 Lite video generation model interface.
Supports Mock mode (PIL+imageio generated videos) and real Veo API.
"""
import os
import base64
from pathlib import Path
from typing import Any

from src.config import load_config, get_config_value


def is_mock_mode() -> bool:
    """Check if Veo is in mock mode (no API key or 'MOCK')."""
    config = load_config()
    api_key = get_config_value("veo.api_key", "MOCK", config)
    return api_key in ("", "MOCK", None)


def generate_video(
    prompt: str,
    first_frame_path: str | None = None,
    aspect_ratio: str = "9:16",
    duration_seconds: int = 5,
    project_name: str = "",
    scene_number: int = 0,
    output_path: str = "",
    **kwargs
) -> dict[str, Any]:
    """
    Generate a video from a text prompt and optional first frame image.
    
    Args:
        prompt: Video generation prompt (Veo-compatible text)
        first_frame_path: Path to first frame image (optional, used as image prompt)
        aspect_ratio: Video aspect ratio (default "9:16" for vertical)
        duration_seconds: Target duration in seconds (5-8)
        project_name: Project name (for logging)
        scene_number: Scene number (for logging)
        output_path: Path to save the output video
        **kwargs: Additional parameters (camera_movement, etc.)
    
    Returns:
        Dict with:
            - success: bool
            - video_path: str (or None on failure)
            - mock: bool
            - error: str (or None)
    """
    if is_mock_mode():
        return _generate_mock_video(
            prompt=prompt,
            first_frame_path=first_frame_path,
            aspect_ratio=aspect_ratio,
            duration_seconds=duration_seconds,
            project_name=project_name,
            scene_number=scene_number,
            output_path=output_path,
            **kwargs
        )
    else:
        return _generate_veo_video(
            prompt=prompt,
            first_frame_path=first_frame_path,
            aspect_ratio=aspect_ratio,
            duration_seconds=duration_seconds,
            project_name=project_name,
            scene_number=scene_number,
            output_path=output_path,
            **kwargs
        )


def _generate_mock_video(
    prompt: str,
    first_frame_path: str | None,
    aspect_ratio: str,
    duration_seconds: int,
    project_name: str,
    scene_number: int,
    output_path: str,
    **kwargs
) -> dict[str, Any]:
    """
    Generate a mock video using PIL + imageio (with imageio-ffmpeg).
    
    Creates a duration_seconds color-gradient MP4 with scene info overlay.
    Falls back to static PIL image if imageio is unavailable.
    """
    try:
        import imageio
        imageio_available = True
    except ImportError:
        imageio_available = False

    if imageio_available:
        return _generate_mock_video_imageio(
            prompt=prompt,
            first_frame_path=first_frame_path,
            duration_seconds=duration_seconds,
            output_path=output_path,
            scene_number=scene_number,
        )
    else:
        return _generate_mock_video_pil_only(
            prompt=prompt,
            first_frame_path=first_frame_path,
            duration_seconds=duration_seconds,
            output_path=output_path,
            scene_number=scene_number,
        )


def _generate_mock_video_imageio(
    prompt: str,
    first_frame_path: str | None,
    duration_seconds: int,
    output_path: str,
    scene_number: int,
) -> dict[str, Any]:
    """
    Generate mock video using PIL + imageio.
    
    Creates a color-gradient animation with scene/shot text overlay.
    Uses imageio with imageio-ffmpeg codec for MP4 H.264 output.
    """
    import imageio
    from PIL import Image, ImageDraw

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    width, height = 720, 1280
    num_frames = min(duration_seconds * 10, 50)  # 10fps up to 5s

    # Color gradient based on scene number (unique per scene)
    base_hue = (scene_number * 40) % 360

    frames = []
    for i in range(num_frames):
        t = i / max(num_frames - 1, 1)

        # Interpolate RGB over time
        r = int(30 + 80 * t)
        g = int(20 + 40 * t)
        b = int(40 + 60 * t)

        img = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(img)

        # Draw gradient background
        for y in range(height):
            ratio = y / height
            cr = int(r * 0.6 + ratio * 30)
            cg = int(g * 0.6 + ratio * 20)
            cb = int(b * 0.6 + ratio * 40)
            for x in range(width):
                img.putpixel((x, y), (cr, cg, cb))

        # Draw scene number
        draw.text(
            (width // 2, height // 2 - 80),
            f"Scene {scene_number}",
            fill=(255, 255, 255),
            anchor="mm"
        )

        # Draw MOCK VIDEO label
        draw.text(
            (width // 2, height // 2 - 10),
            "MOCK VIDEO",
            fill=(255, 255, 0),
            anchor="mm"
        )

        # Draw duration
        draw.text(
            (width // 2, height // 2 + 40),
            f"{duration_seconds}s",
            fill=(180, 180, 180),
            anchor="mm"
        )

        # Convert to numpy array for imageio
        import numpy as np
        frames.append(np.array(img))

    # Write video using imageio with ffmpeg codec
    writer = imageio.get_writer(
        output_path,
        fps=10,
        codec="libx264",
        quality=8,
    )
    for frame in frames:
        writer.append_data(frame)
    writer.close()

    if os.path.exists(output_path):
        return {
            "success": True,
            "video_path": output_path,
            "mock": True,
            "error": None,
        }
    else:
        return {
            "success": False,
            "video_path": None,
            "mock": True,
            "error": "Video file not created",
        }


def _generate_mock_video_pil_only(
    prompt: str,
    first_frame_path: str | None,
    duration_seconds: int,
    output_path: str,
    scene_number: int,
) -> dict[str, Any]:
    """
    Generate mock video using PIL only (no imageio available).
    
    Creates a static image with scene info as a stand-in video placeholder.
    Saves as PNG since MP4 requires encoding tools.
    """
    from PIL import Image, ImageDraw

    try:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

        # Dimensions: 720x1280 (9:16 vertical)
        width, height = 720, 1280

        # Create base image with gradient based on scene number
        image = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(image)

        base_hue = (scene_number * 40) % 360
        r = int(30 + (scene_number * 20) % 100)
        g = int(20 + (scene_number * 15) % 80)
        b = int(40 + (scene_number * 25) % 100)

        # Draw gradient background
        for y in range(height):
            ratio = y / height
            cr = int(r * ratio + 20)
            cg = int(g * ratio + 15)
            cb = int(b * ratio + 30)
            for x in range(width):
                image.putpixel((x, y), (cr, cg, cb))

        # Draw scene number
        draw.text(
            (width // 2, height // 2 - 60),
            f"Scene {scene_number}",
            fill=(255, 255, 255),
            anchor="mm"
        )

        # Draw MOCK VIDEO label
        draw.text(
            (width // 2, height // 2),
            "MOCK VIDEO",
            fill=(255, 255, 0),
            anchor="mm"
        )

        # Draw duration
        draw.text(
            (width // 2, height // 2 + 60),
            f"{duration_seconds}s",
            fill=(180, 180, 180),
            anchor="mm"
        )

        # Save as PNG (video placeholder)
        fallback_path = output_path.replace(".mp4", "_video_placeholder.png")
        image.save(fallback_path)

        return {
            "success": False,
            "video_path": None,
            "mock": True,
            "error": f"imageio not available. Static frame saved to {fallback_path}",
        }

    except Exception as e:
        return {
            "success": False,
            "video_path": None,
            "mock": True,
            "error": str(e),
        }


def _generate_veo_video(
    prompt: str,
    first_frame_path: str | None,
    aspect_ratio: str,
    duration_seconds: int,
    project_name: str,
    scene_number: int,
    output_path: str,
    **kwargs
) -> dict[str, Any]:
    """
    Generate video using real Google Veo 3.1 Lite API.
    
    Based on Jellyfish implementation using Gemini API:
    - Endpoint: POST /v1beta/models/{model}:predictLongRunning
    - Model: veo-3.1-lite-generate-preview
    - Input: prompt + optional image (first frame as base64)
    - Poll operation until done
    - Extract video URL from response
    """
    import requests
    import time

    config = load_config()
    api_key = get_config_value("veo.api_key", "", config)
    model = get_config_value("veo.model", "veo-3.1-lite-generate-preview", config)
    endpoint_base = get_config_value(
        "veo.endpoint_base",
        "https://generativelanguage.googleapis.com",
        config
    )

    if not api_key:
        return {
            "success": False,
            "video_path": None,
            "mock": False,
            "error": "No Veo API key configured",
        }

    # Build request payload
    payload = {
        "prompt": prompt,
    }

    if first_frame_path and os.path.exists(first_frame_path):
        with open(first_frame_path, "rb") as f:
            img_data = base64.b64encode(f.read()).decode("utf-8")
        payload["image"] = {
            "bytesBase64Encoded": img_data,
            "mimeType": "image/png",
        }

    # Aspect ratio mapping
    aspect_map = {"9:16": "VIDEO_ASPECT_RATIO_9X16", "16:9": "VIDEO_ASPECT_RATIO_16X9"}
    payload["aspectRatio"] = aspect_map.get(aspect_ratio, "VIDEO_ASPECT_RATIO_9X16")
    payload["durationSeconds"] = min(max(duration_seconds, 4), 8)

    # Submit generation request
    endpoint = f"{endpoint_base}/v1beta/models/{model}:predictLongRunning"
    params = {"key": api_key}

    try:
        response = requests.post(endpoint, params=params, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()

        operation_name = data.get("name", "")
        if not operation_name:
            return {
                "success": False,
                "video_path": None,
                "mock": False,
                "error": f"No operation name returned: {data}",
            }

        # Poll for completion
        poll_url = f"{endpoint_base}/v1/{operation_name}"
        max_polls = 60
        poll_interval = 10

        for _ in range(max_polls):
            time.sleep(poll_interval)
            poll_resp = requests.get(poll_url, params=params, timeout=30)
            poll_resp.raise_for_status()
            poll_data = poll_resp.json()

            if "done" in poll_data and poll_data["done"]:
                break
        else:
            return {
                "success": False,
                "video_path": None,
                "mock": False,
                "error": "Veo generation timed out",
            }

        # Extract video URL
        if "response" in poll_data:
            gen_resp = poll_data["response"]
            if "generateVideoResponse" in gen_resp:
                samples = gen_resp["generateVideoResponse"].get("generatedSamples", [])
                if samples:
                    video_uri = samples[0]["video"]["uri"]
                    return _download_video(video_uri, output_path, api_key)

        return {
            "success": False,
            "video_path": None,
            "mock": False,
            "error": f"Unexpected response structure: {poll_data}",
        }

    except Exception as e:
        return {
            "success": False,
            "video_path": None,
            "mock": False,
            "error": str(e),
        }


def _download_video(uri: str, output_path: str, api_key: str) -> dict[str, Any]:
    """Download video from URI to local path."""
    import requests

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    try:
        response = requests.get(uri, timeout=300)
        response.raise_for_status()
        with open(output_path, "wb") as f:
            f.write(response.content)
        return {
            "success": True,
            "video_path": output_path,
            "mock": False,
            "error": None,
        }
    except Exception as e:
        return {
            "success": False,
            "video_path": None,
            "mock": False,
            "error": f"Failed to download video: {e}",
        }
