import logging
import os
import base64
import time

import requests
from typing import Annotated
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage
from openai import OpenAI

from src.agents.llm import get_llm_by_type
from src.config import VL_API_KEY, VL_BASE_URL
from .decorators import log_io
from ..config.env import IMAGE_GENERATE_MODEL, IMAGE_EDIT_MODEL

logger = logging.getLogger(__name__)

# 获取项目根目录（src/tools/vision.py -> 项目根目录）
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")


def _resolve_image_path(image_path: str) -> str:
    """将相对路径转换为绝对路径"""
    if os.path.isabs(image_path):
        return image_path
    # 尝试相对于项目根目录
    abs_path = os.path.join(PROJECT_ROOT, image_path)
    logger.info(f"{image_path} =====-> {abs_path}")
    if os.path.exists(abs_path):
        return abs_path
    # 如果还是找不到，返回原路径让后续报错
    return image_path


def _get_openai_client():
    return OpenAI(api_key=VL_API_KEY, base_url=VL_BASE_URL)


@tool
@log_io
def text_to_image_tool(
    prompt: Annotated[str, "The text description of the image to generate."],
    filename: Annotated[str, "The filename to save the generated image as (e.g., 'generated_image.png')."]
):
    """Generate an image from a text description."""
    try:
        os.makedirs(ASSETS_DIR, exist_ok=True)
        filepath = os.path.join(ASSETS_DIR, filename)
        
        client = _get_openai_client()
        logger.info(f"Generating image with prompt: {prompt}")
        
        # Note: Model might need adjustment based on provider (dall-e-3, dall-e-2, etc.)
        response = client.images.generate(
            model=IMAGE_GENERATE_MODEL,
            prompt=prompt,
            size="1024x1024",
            quality="standard",
            n=1,
        )
        
        image_url = response.data[0].url
        logger.info(f"Image generated at URL: {image_url}")
        
        # Download and save the image
        img_data = requests.get(image_url).content
        with open(filepath, 'wb') as f:
            f.write(img_data)
        time.sleep(2)
        return f"Image successfully generated and saved to {filepath}"
    except Exception as e:
        logger.error(f"Text to image generation failed: {e}")
        return f"Error generating image: {e}"

@tool
@log_io
def image_understanding_tool(
    image_path: Annotated[str, "The path to the image file to analyze."],
    query: Annotated[str, "The question or query about the image."]
):
    """Analyze an image and answer a question about it."""
    try:
        image_path = _resolve_image_path(image_path)
        if not os.path.exists(image_path):
             return f"Error: Image file not found at {image_path}"

        def encode_image(path):
            with open(path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        
        base64_image = encode_image(image_path)
        
        llm = get_llm_by_type("vision")
        query = f"notes: Always use the same language as the initial question. {query}"
        message = HumanMessage(
            content=[
                {"type": "text", "text": query},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{base64_image}"
                    },
                },
            ]
        )
        
        logger.info(f"Analyzing image at {image_path} with query: {query}")
        response = llm.invoke([message])
        
        content = response.content
        if not content:
            logger.warning("Image understanding returned empty response.")
            return "Error: The model returned an empty response. Please try a different query or image."
            
        logger.info(f"Image understanding result (first 100 chars): {str(content)[:100]}...")
        return content
    except Exception as e:
        logger.error(f"Image understanding failed: {e}")
        return f"Error analyzing image: {e}"

@tool
@log_io
def image_editing_tool(
    image_path: Annotated[str, "The path to the source image file to edit."],
    prompt: Annotated[str, "The text description of how to edit the image."],
    filename: Annotated[str, "The filename to save the edited image as."]
):
    """Edit an existing image based on a text prompt."""
    try:
        image_path = _resolve_image_path(image_path)
        if not os.path.exists(image_path):
             return f"Error: Source image file not found at {image_path}"

        os.makedirs(ASSETS_DIR, exist_ok=True)
        filepath = os.path.join(ASSETS_DIR, filename)
        
        client = _get_openai_client()
        logger.info(f"Editing image at {image_path} with prompt: {prompt}")
        
        # Use client.images.edit for image editing
        # Note: The input image must be a valid PNG file, less than 4MB, and square.
        # If mask is not provided, the image must have transparency, which will be treated as the mask.
        response = client.images.edit(
            image=open(image_path, "rb"),
            model=IMAGE_EDIT_MODEL,
            prompt=prompt,
            size="1024x1024",
            n=1,
        )
        
        image_url = response.data[0].url
        logger.info(f"Edited image generated at URL: {image_url}")

        # Download and save the image with robust handling
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        img_response = requests.get(image_url, headers=headers, timeout=30)
        if img_response.status_code == 200:
            with open(filepath, 'wb') as f:
                f.write(img_response.content)
            
            file_size = os.path.getsize(filepath)
            logger.info(f"Image saved to {filepath}, size: {file_size} bytes")
        else:
            logger.error(f"Failed to download image from {image_url}, status code: {img_response.status_code}")
            return f"Error: Failed to download generated image. Status: {img_response.status_code}"
            
        return f"Image successfully edited and saved to {filepath}"

    except Exception as e:
        logger.error(f"Image editing failed: {e}")
        return f"Error editing image: {e}"
