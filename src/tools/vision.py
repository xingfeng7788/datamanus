import logging
import os
import base64
import time

import requests
from typing import Annotated, Optional
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage
from openai import OpenAI

from src.service.llm_service import get_image_gen_config, get_image_edit_config
from .decorators import log_io

logger = logging.getLogger(__name__)

# 获取项目根目录（src/tools/vision.py -> 项目根目录）
ASSETS_DIR = "assets"

# 火山引擎 Seedream 支持的 provider_type 标识
VOLCENGINE_PROVIDER_TYPES = ["volcengine", "volc", "seedream", "ark"]


def _get_image_client_from_config(config: dict) -> OpenAI:
    """根据图像配置创建 OpenAI 客户端"""
    return OpenAI(
        api_key=config.get("api_key"),
        base_url=config.get("base_url"),
    )


def _is_volcengine_seedream(config: dict) -> bool:
    """判断是否为火山引擎 Seedream 模型"""
    provider_type = config.get("provider_type", "").lower()
    model_name = config.get("model", "").lower()
    
    # 通过 provider_type 判断
    if any(vt in provider_type for vt in VOLCENGINE_PROVIDER_TYPES):
        return True
    
    # 通过模型名称判断（seedream 系列模型）
    if "seedream" in model_name or "seededit" in model_name:
        return True
    
    return False


def _build_seedream_size(size: Optional[str] = None) -> str:
    """
    构建火山引擎 Seedream 的 size 参数
    Seedream 支持: 2K, 4K 或具体像素值如 2048x2048
    总像素取值范围: [2560x1440=3686400, 4096x4096=16777216]
    """
    if size:
        # 如果已经是 Seedream 支持的格式，直接返回
        if size in ["2K", "4K"]:
            return size
        # 尝试解析 OpenAI 格式的 size（如 1024x1024）
        try:
            w, h = map(int, size.lower().split("x"))
            total_pixels = w * h
            # Seedream 最小像素要求 3686400，如果不满足则使用默认值
            if total_pixels < 3686400:
                return "2048x2048"  # 使用 Seedream 默认值
            return f"{w}x{h}"
        except:
            pass
    return "2048x2048"  # Seedream 默认值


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
        
        # 从数据库或环境变量获取图像生成模型配置
        img_config = get_image_gen_config()
        client = _get_image_client_from_config(img_config)
        logger.info(f"Generating image with prompt: {prompt}")
        
        # 判断是否为火山引擎 Seedream 模型
        is_seedream = _is_volcengine_seedream(img_config)
        extra_params = img_config.get("extra_params", {})
        
        if is_seedream:
            # 火山引擎 Seedream API 参数
            size = extra_params.get("size", "2048x2048")
            size = _build_seedream_size(size)
            
            # 构建请求参数
            request_params = {
                "model": img_config["model"],
                "prompt": prompt,
                "size": size,
                "n": 1,
            }
            
            # 可选参数：水印
            if "watermark" in extra_params:
                request_params["watermark"] = extra_params["watermark"]
            
            # 可选参数：guidance_scale（仅 seedream-3.0 支持）
            if "guidance_scale" in extra_params:
                request_params["guidance_scale"] = extra_params["guidance_scale"]
            
            # 可选参数：组图功能（仅 seedream-4.5/4.0 支持）
            if "sequential_image_generation" in extra_params:
                request_params["sequential_image_generation"] = extra_params["sequential_image_generation"]
            
            # 可选参数：返回格式
            if "response_format" in extra_params:
                request_params["response_format"] = extra_params["response_format"]
            
            logger.info(f"Using Seedream API with params: {request_params}")
            response = client.images.generate(**request_params)
        else:
            # OpenAI / DashScope 等标准 API 参数
            response = client.images.generate(
                model=img_config["model"],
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
        if not os.path.exists(image_path):
             return f"Error: Image file not found at {image_path}"

        def encode_image(path):
            with open(path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        
        base64_image = encode_image(image_path)
        
        # 优先从数据库获取 VL 模型配置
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

@tool
@log_io
def image_editing_tool(
    image_path: Annotated[str, "The path to the source image file to edit."],
    prompt: Annotated[str, "The text description of how to edit the image."],
    filename: Annotated[str, "The filename to save the edited image as."]
):
    """Edit an existing image based on a text prompt."""
    try:
        if not os.path.exists(image_path):
             return f"Error: Source image file not found at {image_path}"

        os.makedirs(ASSETS_DIR, exist_ok=True)
        filepath = os.path.join(ASSETS_DIR, filename)
        
        # 从数据库或环境变量获取图像编辑模型配置
        img_config = get_image_edit_config()
        client = _get_image_client_from_config(img_config)
        logger.info(f"Editing image at {image_path} with prompt: {prompt}")
        
        # 判断是否为火山引擎 Seedream/Seededit 模型
        is_seedream = _is_volcengine_seedream(img_config)
        extra_params = img_config.get("extra_params", {})
        
        if is_seedream:
            # 火山引擎 Seedream/Seededit 使用 images.generate 接口，通过 image 参数传入参考图
            # 读取图片并转为 base64
            with open(image_path, "rb") as f:
                image_data = f.read()
            
            # 获取图片格式
            image_ext = os.path.splitext(image_path)[1].lower().replace(".", "")
            if image_ext == "jpg":
                image_ext = "jpeg"
            
            base64_image = base64.b64encode(image_data).decode('utf-8')
            image_base64_url = f"data:image/{image_ext};base64,{base64_image}"
            
            size = extra_params.get("size", "2048x2048")
            size = _build_seedream_size(size)
            
            # 构建请求参数 - Seedream 图生图使用 images.generate 接口
            request_params = {
                "model": img_config["model"],
                "prompt": prompt,
                "image": image_base64_url,  # Seedream 通过 image 参数传入参考图
                "size": size,
                "n": 1,
            }
            
            # 可选参数：水印
            if "watermark" in extra_params:
                request_params["watermark"] = extra_params["watermark"]
            
            # 可选参数：guidance_scale（seededit-3.0-i2i 默认 5.5）
            if "guidance_scale" in extra_params:
                request_params["guidance_scale"] = extra_params["guidance_scale"]
            
            # 可选参数：返回格式
            if "response_format" in extra_params:
                request_params["response_format"] = extra_params["response_format"]
            
            logger.info(f"Using Seedream/Seededit API for image editing")
            response = client.images.generate(**request_params)
        else:
            # OpenAI 标准 images.edit 接口
            # Note: The input image must be a valid PNG file, less than 4MB, and square.
            # If mask is not provided, the image must have transparency, which will be treated as the mask.
            response = client.images.edit(
                image=open(image_path, "rb"),
                model=img_config["model"],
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
