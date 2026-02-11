"""
火山引擎 Seedream 图像服务实现
支持文生图、图生图、多图融合、组图生成等高级功能
"""

import os
import base64
import logging
import requests
from typing import Optional, List, Union

from openai import OpenAI
from src.service.image.base import ImageProvider, ImageGenerationResult

logger = logging.getLogger(__name__)

ASSETS_DIR = "assets"


class VolcengineImageProvider(ImageProvider):
    """火山引擎 Seedream 图像服务提供者"""
    
    def __init__(self, config: dict):
        super().__init__(config)
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )
    
    def _build_size(self, size: Optional[str] = None) -> str:
        """
        构建 Seedream 的 size 参数
        支持: 2K, 4K 或具体像素值如 2048x2048
        总像素取值范围: [2560x1440=3686400, 4096x4096=16777216]
        """
        if size:
            if size in ["2K", "4K"]:
                return size
            try:
                w, h = map(int, size.lower().split("x"))
                total_pixels = w * h
                if total_pixels < 3686400:
                    return "2048x2048"
                return f"{w}x{h}"
            except:
                pass
        return self.extra_params.get("size", "2K")
    
    def _encode_image_to_base64_url(self, image_path: str) -> str:
        """将本地图片编码为 base64 URL"""
        with open(image_path, "rb") as f:
            image_data = f.read()
        
        image_ext = os.path.splitext(image_path)[1].lower().replace(".", "")
        if image_ext == "jpg":
            image_ext = "jpeg"
        
        base64_image = base64.b64encode(image_data).decode('utf-8')
        return f"data:image/{image_ext};base64,{base64_image}"
    
    def _save_response_images(
        self,
        response,
        filename: str,
    ) -> List[str]:
        """保存响应中的图片"""
        base_name, ext = os.path.splitext(filename)
        if not ext:
            ext = ".png"
        
        saved_files = []
        for idx, img_data in enumerate(response.data):
            if len(response.data) == 1:
                current_filename = filename if ext in filename else f"{base_name}{ext}"
            else:
                current_filename = f"{base_name}_{idx + 1}{ext}"
            
            filepath = os.path.join(ASSETS_DIR, current_filename)
            
            if img_data.b64_json:
                try:
                    image_bytes = base64.b64decode(img_data.b64_json)
                    with open(filepath, "wb") as f:
                        f.write(image_bytes)
                    saved_files.append(filepath)
                    logger.info(f"Image {idx + 1} saved to {filepath}")
                except Exception as e:
                    logger.error(f"Error saving image {idx + 1}: {e}")
            elif img_data.url:
                logger.info(f"Image {idx + 1} generated at URL: {img_data.url}")
                try:
                    img_content = requests.get(img_data.url, timeout=30).content
                    with open(filepath, 'wb') as f:
                        f.write(img_content)
                    saved_files.append(filepath)
                except Exception as e:
                    logger.error(f"Error downloading image {idx + 1}: {e}")
        
        return saved_files
    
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
            
            image_count = max(1, min(4, image_count or 1))
            size = self._build_size(size)
            
            logger.info(f"[Volcengine] Generating image with prompt: {prompt[:50]}..., count: {image_count}")
            
            extra_body = {"watermark": False}
            
            # 组图功能：仅 seedream-4.5/4.0 支持
            if image_count > 1:
                extra_body["sequential_image_generation"] = "auto"
                extra_body["sequential_image_generation_options"] = {
                    "max_images": image_count
                }
                logger.info(f"Sequential image generation enabled with max_images: {image_count}")
            
            response = self.client.images.generate(
                model=self.model,
                prompt=prompt,
                size=size,
                response_format="url",
                extra_body=extra_body,
            )
            
            logger.info(f"[Volcengine] Received {len(response.data)} images")
            saved_files = self._save_response_images(response, filename)
            
            return ImageGenerationResult(success=True, saved_files=saved_files)
            
        except Exception as e:
            logger.error(f"[Volcengine] Text to image failed: {e}")
            return ImageGenerationResult(success=False, error=str(e))
    
    def image_to_image(
        self,
        image_path: str,
        prompt: str,
        filename: str,
        size: Optional[str] = None,
    ) -> ImageGenerationResult:
        """图生图：基于单张参考图生成新图像"""
        try:
            if not os.path.exists(image_path):
                return ImageGenerationResult(
                    success=False,
                    error=f"Source image file not found at {image_path}"
                )
            
            os.makedirs(ASSETS_DIR, exist_ok=True)
            size = self._build_size(size)
            
            logger.info(f"[Volcengine] Image to image at {image_path} with prompt: {prompt[:50]}...")
            
            # 将图片编码为 base64 URL
            image_base64_url = self._encode_image_to_base64_url(image_path)
            
            response = self.client.images.generate(
                model=self.model,
                prompt=prompt,
                size=size,
                response_format="url",
                extra_body={
                    "image": image_base64_url,
                    "watermark": False,
                },
            )
            
            saved_files = self._save_response_images(response, filename)
            return ImageGenerationResult(success=True, saved_files=saved_files)
            
        except Exception as e:
            logger.error(f"[Volcengine] Image to image failed: {e}")
            return ImageGenerationResult(success=False, error=str(e))
    
    def multi_image_fusion(
        self,
        image_paths: List[str],
        prompt: str,
        filename: str,
        size: Optional[str] = None,
    ) -> ImageGenerationResult:
        """
        多图融合：融合多张参考图的特征生成新图像
        如：将图1的服装换为图2的服装
        """
        try:
            # 验证所有图片存在
            for path in image_paths:
                if not os.path.exists(path):
                    return ImageGenerationResult(
                        success=False,
                        error=f"Image file not found at {path}"
                    )
            
            os.makedirs(ASSETS_DIR, exist_ok=True)
            size = self._build_size(size)
            
            logger.info(f"[Volcengine] Multi-image fusion with {len(image_paths)} images, prompt: {prompt[:50]}...")
            
            # 将所有图片编码为 base64 URL 列表
            image_urls = [self._encode_image_to_base64_url(p) for p in image_paths]
            
            response = self.client.images.generate(
                model=self.model,
                prompt=prompt,
                size=size,
                response_format="url",
                extra_body={
                    "image": image_urls,
                    "watermark": False,
                    "sequential_image_generation": "disabled",
                },
            )
            
            saved_files = self._save_response_images(response, filename)
            return ImageGenerationResult(success=True, saved_files=saved_files)
            
        except Exception as e:
            logger.error(f"[Volcengine] Multi-image fusion failed: {e}")
            return ImageGenerationResult(success=False, error=str(e))
    
    def generate_image_series(
        self,
        prompt: str,
        filename: str,
        image_count: int = 4,
        reference_images: Optional[List[str]] = None,
        size: Optional[str] = None,
    ) -> ImageGenerationResult:
        """
        组图生成：生成一组内容关联的图像
        支持：
        - 文生组图：仅文本输入
        - 单张图生组图：一张参考图 + 文本
        - 多参考图生组图：多张参考图 + 文本
        """
        try:
            os.makedirs(ASSETS_DIR, exist_ok=True)
            
            image_count = max(1, min(4, image_count or 4))
            size = self._build_size(size)
            
            logger.info(f"[Volcengine] Generating image series, count: {image_count}, prompt: {prompt[:50]}...")
            
            extra_body = {
                "watermark": False,
                "sequential_image_generation": "auto",
                "sequential_image_generation_options": {
                    "max_images": image_count
                },
            }
            
            # 处理参考图片
            if reference_images:
                for path in reference_images:
                    if not os.path.exists(path):
                        return ImageGenerationResult(
                            success=False,
                            error=f"Reference image not found at {path}"
                        )
                
                if len(reference_images) == 1:
                    extra_body["image"] = self._encode_image_to_base64_url(reference_images[0])
                else:
                    extra_body["image"] = [self._encode_image_to_base64_url(p) for p in reference_images]
            
            response = self.client.images.generate(
                model=self.model,
                prompt=prompt,
                size=size,
                response_format="url",
                extra_body=extra_body,
            )
            
            logger.info(f"[Volcengine] Received {len(response.data)} images in series")
            saved_files = self._save_response_images(response, filename)
            
            return ImageGenerationResult(success=True, saved_files=saved_files)
            
        except Exception as e:
            logger.error(f"[Volcengine] Image series generation failed: {e}")
            return ImageGenerationResult(success=False, error=str(e))
