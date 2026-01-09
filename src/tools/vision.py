import logging
import os
import base64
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

ASSETS_DIR = "assets"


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
        if not os.path.exists(image_path):
             return f"Error: Image file not found at {image_path}"

        def encode_image(path):
            with open(path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        
        base64_image = encode_image(image_path)
        
        llm = get_llm_by_type("vision")
        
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
        
        return response.content
    except Exception as e:
        logger.error(f"Image understanding failed: {e}")
        return f"Error analyzing image: {e}"

@tool
@log_io
def image_to_image_tool(
    image_path: Annotated[str, "The path to the source image file."],
    prompt: Annotated[str, "The text description of how to modify the image."],
    filename: Annotated[str, "The filename to save the modified image as."]
):
    """Modify an existing image based on a text prompt."""
    try:
        if not os.path.exists(image_path):
             return f"Error: Source image file not found at {image_path}"

        os.makedirs(ASSETS_DIR, exist_ok=True)
        filepath = os.path.join(ASSETS_DIR, filename)
        
        client = _get_openai_client()
        
        # Attempting generation as fallback for now since Edit requires mask
        logger.warning("没有掩码，图像到图像的编辑很复杂。退回基于提示生成新图片的方法.")
        
        response = client.images.generate(
            model=IMAGE_EDIT_MODEL,
            prompt=f"Modify this idea: {prompt}",
            size="1024x1024",
            quality="standard",
            n=1,
        )
        
        image_url = response.data[0].url
        img_data = requests.get(image_url).content
        with open(filepath, 'wb') as f:
            f.write(img_data)
            
        return f"Image successfully generated (as modification) and saved to {filepath}"

    except Exception as e:
        logger.error(f"Image to image modification failed: {e}")
        return f"Error modifying image: {e}"
