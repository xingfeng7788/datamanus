"""
视觉相关工具
包括文生图、图生图、图像理解等功能
"""

import logging
import os
import base64
import time
from typing import Annotated, Optional, List

from langchain_core.tools import tool
from langchain_core.messages import HumanMessage

from src.service.image.factory import ImageFactory
from .decorators import log_io

logger = logging.getLogger(__name__)

ASSETS_DIR = "assets"


@tool
@log_io
def text_to_image_tool(
    prompt: Annotated[str, "The text description of the image to generate."],
    filename: Annotated[str, "The filename to save the generated image as (e.g., 'generated_image.png')."],
    image_count: Annotated[Optional[int], "Number of images to generate (1-4). When > 1, generates a series of coherent/related images (Seedream only)."] = 1
):
    """Generate image(s) from text description.
    
    Capabilities:
    - Generate single image: Set image_count=1 (default)
    - Generate image series: Set image_count=2-4 to generate coherent/related images (Seedream only)
    
    Examples:
    - "生成一张猫的图片" -> image_count=1
    - "生成一组四季变化的庭院图片" -> image_count=4
    - "Generate a series of 4 images showing a character in different poses" -> image_count=4
    """
    provider = ImageFactory.get_image_gen_provider()
    if not provider:
        return "Error: No image generation model configured. Please configure in Admin Panel."
    
    result = provider.text_to_image(
        prompt=prompt,
        filename=filename,
        image_count=image_count or 1,
    )
    
    time.sleep(0.5)
    return result.message


@tool
@log_io
def image_to_image_tool(
    prompt: Annotated[str, "The text description of how to transform/edit the image(s)."],
    filename: Annotated[str, "The filename to save the result image as."],
    image_path: Annotated[Optional[str], "Path to a single reference image for editing/transformation."] = None,
    image_paths: Annotated[Optional[List[str]], "List of image paths for multi-image fusion (2-4 images, Seedream only)."] = None,
    image_count: Annotated[Optional[int], "Number of output images (1-4). When > 1, generates a series based on reference(s) (Seedream only)."] = 1
):
    """Transform, edit, or fuse images based on text description.
    
    Capabilities:
    1. Single image editing (image_path + prompt):
       - Edit image content (add/remove elements, change colors)
       - Transform style (cartoon, oil painting, etc.)
       - Example: "将服装材质改为透明玻璃"
    
    2. Multi-image fusion (image_paths + prompt, Seedream only):
       - Fuse elements from multiple images
       - Example: "将图1的服装换为图2的服装" with image_paths=["person.png", "clothes.png"]
    
    3. Image-to-series (image_path/image_paths + prompt + image_count > 1, Seedream only):
       - Generate a series of related images based on reference(s)
       - Example: "生成4张不同场景的图片" with image_count=4
    
    Parameter combinations:
    - image_path only: Single image editing
    - image_paths only: Multi-image fusion (Seedream)
    - image_path + image_count > 1: Single reference to series (Seedream)
    - image_paths + image_count > 1: Multi-reference to series (Seedream)
    """
    provider = ImageFactory.get_image_gen_provider()
    if not provider:
        return "Error: No image generation model configured. Please configure in Admin Panel."
    
    image_count = max(1, min(4, image_count or 1))
    
    # 多图融合或多图生组图
    if image_paths and len(image_paths) > 1:
        if not ImageFactory.supports_multi_image_fusion():
            return "Error: Multi-image fusion is only supported by Volcengine Seedream models."
        
        if image_count > 1:
            # 多图生组图
            result = provider.generate_image_series(
                prompt=prompt,
                filename=filename,
                image_count=image_count,
                reference_images=image_paths,
            )
        else:
            # 多图融合生单图
            result = provider.multi_image_fusion(
                image_paths=image_paths,
                prompt=prompt,
                filename=filename,
            )
    # 单图编辑或单图生组图
    elif image_path:
        if image_count > 1:
            # 单图生组图
            if not ImageFactory.supports_image_series():
                return "Error: Image series generation is only supported by Volcengine Seedream models."
            result = provider.generate_image_series(
                prompt=prompt,
                filename=filename,
                image_count=image_count,
                reference_images=[image_path],
            )
        else:
            # 单图编辑
            result = provider.image_to_image(
                image_path=image_path,
                prompt=prompt,
                filename=filename,
            )
    else:
        return "Error: Please provide either 'image_path' for single image editing or 'image_paths' for multi-image fusion."
    
    time.sleep(0.5)
    return result.message


@tool
@log_io
def image_understanding_tool(
    image_path: Annotated[str, "The path to the image file to analyze."],
    query: Annotated[str, "The question or query about the image."]
):
    """Analyze an image and answer a question about it.
    
    Use this tool to:
    - Describe image content
    - Answer questions about the image
    - Extract text from images (OCR)
    - Identify objects, people, scenes
    """
    try:
        if not os.path.exists(image_path):
            return f"Error: Image file not found at {image_path}"

        def encode_image(path):
            with open(path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        
        base64_image = encode_image(image_path)
        
        # 从数据库获取 VL 模型配置
        from src.service.model_factory import model_factory
        from src.models.model_config import ModelType
        
        vl_config = model_factory.get_llm_config(ModelType.VL)
        
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(
            model=vl_config["model"],
            base_url=vl_config.get("base_url"),
            api_key=vl_config.get("api_key"),
            temperature=vl_config.get("temperature", 0.0),
        )
        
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
