"""
OpenAI 图像服务实现
支持 OpenAI DALL-E 及兼容 API（如 DashScope）
"""

import os
import logging
import requests
from typing import Optional, List

from openai import OpenAI
from src.service.image.base import ImageProvider, ImageGenerationResult

logger = logging.getLogger(__name__)

ASSETS_DIR = "assets"


class OpenAIImageProvider(ImageProvider):
    """OpenAI 图像服务提供者"""
    
    def __init__(self, config: dict):
        super().__init__(config)
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )
    
    def text_to_image(
        self,
        prompt: str,
        filename: str,
        image_count: int = 1,
        size: Optional[str] = None,
    ) -> ImageGenerationResult:
        """文生图"""
        try:
            os.makedirs(ASSETS_DIR, exist_ok=True)
            
            # 规范化参数
            image_count = max(1, min(4, image_count or 1))
            size = size or "1024x1024"
            
            # 准备文件名
            base_name, ext = os.path.splitext(filename)
            if not ext:
                ext = ".png"
            
            logger.info(f"[OpenAI] Generating {image_count} image(s) with prompt: {prompt[:50]}...")
            
            response = self.client.images.generate(
                model=self.model,
                prompt=prompt,
                size=size,
                quality="standard",
                n=image_count,
            )
            
            saved_files = []
            for idx, img_data in enumerate(response.data):
                image_url = img_data.url
                
                if len(response.data) == 1:
                    current_filename = filename if ext in filename else f"{base_name}{ext}"
                else:
                    current_filename = f"{base_name}_{idx + 1}{ext}"
                
                filepath = os.path.join(ASSETS_DIR, current_filename)
                logger.info(f"Image {idx + 1} generated at URL: {image_url}")
                
                img_content = requests.get(image_url, timeout=30).content
                with open(filepath, 'wb') as f:
                    f.write(img_content)
                saved_files.append(filepath)
            
            return ImageGenerationResult(success=True, saved_files=saved_files)
            
        except Exception as e:
            logger.error(f"[OpenAI] Text to image failed: {e}")
            return ImageGenerationResult(success=False, error=str(e))
    
    def image_to_image(
        self,
        image_path: str,
        prompt: str,
        filename: str,
        size: Optional[str] = None,
    ) -> ImageGenerationResult:
        """图生图（使用 images.edit 接口）"""
        try:
            if not os.path.exists(image_path):
                return ImageGenerationResult(
                    success=False,
                    error=f"Source image file not found at {image_path}"
                )
            
            os.makedirs(ASSETS_DIR, exist_ok=True)
            filepath = os.path.join(ASSETS_DIR, filename)
            size = size or "1024x1024"
            
            logger.info(f"[OpenAI] Editing image at {image_path} with prompt: {prompt[:50]}...")
            
            # OpenAI images.edit 接口
            # Note: 输入图片必须是 PNG 格式，小于 4MB，且为正方形
            response = self.client.images.edit(
                image=open(image_path, "rb"),
                model=self.model,
                prompt=prompt,
                size=size,
                n=1,
            )
            
            image_url = response.data[0].url
            logger.info(f"Edited image generated at URL: {image_url}")
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            img_response = requests.get(image_url, headers=headers, timeout=30)
            if img_response.status_code == 200:
                with open(filepath, 'wb') as f:
                    f.write(img_response.content)
                return ImageGenerationResult(success=True, saved_files=[filepath])
            else:
                return ImageGenerationResult(
                    success=False,
                    error=f"Failed to download image. Status: {img_response.status_code}"
                )
                
        except Exception as e:
            logger.error(f"[OpenAI] Image editing failed: {e}")
            return ImageGenerationResult(success=False, error=str(e))
