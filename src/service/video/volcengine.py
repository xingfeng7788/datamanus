"""
火山引擎 Seedance 视频生成服务实现
支持文生视频、图生视频（首帧/首尾帧）、参考生视频
"""

import os
import base64
import logging
import time
import requests
from typing import Optional, List

from src.service.video.base import VideoProvider, VideoGenerationResult

logger = logging.getLogger(__name__)

ASSETS_DIR = "assets"


class VolcengineVideoProvider(VideoProvider):
    """火山引擎 Seedance 视频服务提供者"""
    
    def __init__(self, config: dict):
        super().__init__(config)
        # 使用 volcengine-python-sdk[ark]
        try:
            from volcenginesdkarkruntime import Ark
            self.client = Ark(
                api_key=self.api_key,
                base_url=self.base_url or "https://ark.cn-beijing.volces.com/api/v3",
            )
        except ImportError:
            logger.warning("volcenginesdkarkruntime not installed, using requests")
            self.client = None
    
    def _encode_image_to_base64_url(self, image_path: str) -> str:
        """将本地图片编码为 base64 URL"""
        with open(image_path, "rb") as f:
            image_data = f.read()
        
        image_ext = os.path.splitext(image_path)[1].lower().replace(".", "")
        if image_ext == "jpg":
            image_ext = "jpeg"
        
        base64_image = base64.b64encode(image_data).decode('utf-8')
        return f"data:image/{image_ext};base64,{base64_image}"
    
    def _download_video(self, video_url: str, filename: str) -> str:
        """下载视频到本地"""
        os.makedirs(ASSETS_DIR, exist_ok=True)
        filepath = os.path.join(ASSETS_DIR, filename)
        
        response = requests.get(video_url, stream=True, timeout=120)
        response.raise_for_status()
        
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        logger.info(f"Video downloaded to {filepath}")
        return filepath
    
    def _poll_task(self, task_id: str, timeout: int = 600) -> dict:
        """轮询任务状态"""
        start_time = time.time()
        
        while True:
            if time.time() - start_time > timeout:
                raise TimeoutError(f"Task {task_id} timed out after {timeout}s")
            
            result = self.client.content_generation.tasks.get(task_id=task_id)
            status = result.status
            
            logger.info(f"Task {task_id} status: {status}")
            
            if status == "succeeded":
                return {
                    "status": "succeeded",
                    "video_url": result.content.video_url if result.content else None,
                    "duration": getattr(result, 'duration', None),
                    "resolution": getattr(result, 'resolution', None),
                }
            elif status == "failed":
                error_msg = str(result.error) if result.error else "Unknown error"
                raise Exception(f"Task failed: {error_msg}")
            
            time.sleep(10)

    def text_to_video(
        self,
        prompt: str,
        filename: str,
        duration: int = 5,
        resolution: str = "720P",
        ratio: str = "16:9",
    ) -> VideoGenerationResult:
        """文生视频"""
        try:
            if not self.client:
                return VideoGenerationResult(
                    success=False,
                    error="volcenginesdkarkruntime not installed"
                )
            
            os.makedirs(ASSETS_DIR, exist_ok=True)
            
            logger.info(f"[Volcengine] Text to video: {prompt[:50]}...")
            
            # 创建任务
            create_result = self.client.content_generation.tasks.create(
                model=self.model,
                content=[
                    {
                        "type": "text",
                        "text": prompt
                    }
                ],
                ratio=ratio,
                duration=duration,
                watermark=False,
            )
            
            task_id = create_result.id
            logger.info(f"[Volcengine] Task created: {task_id}")
            
            # 轮询等待结果
            result = self._poll_task(task_id)
            
            # 下载视频
            if result.get("video_url"):
                video_path = self._download_video(result["video_url"], filename)
                return VideoGenerationResult(
                    success=True,
                    video_path=video_path,
                    video_url=result["video_url"],
                    task_id=task_id,
                    duration=result.get("duration"),
                    resolution=result.get("resolution"),
                )
            
            return VideoGenerationResult(
                success=False,
                error="No video URL in response"
            )
            
        except Exception as e:
            logger.error(f"[Volcengine] Text to video failed: {e}")
            return VideoGenerationResult(success=False, error=str(e))
    
    def image_to_video(
        self,
        prompt: str,
        filename: str,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        duration: int = 5,
        resolution: str = "720P",
        ratio: str = "adaptive",
    ) -> VideoGenerationResult:
        """图生视频：基于首帧/首尾帧生成视频"""
        try:
            if not self.client:
                return VideoGenerationResult(
                    success=False,
                    error="volcenginesdkarkruntime not installed"
                )
            
            if not first_frame_path:
                return VideoGenerationResult(
                    success=False,
                    error="first_frame_path is required"
                )
            
            if not os.path.exists(first_frame_path):
                return VideoGenerationResult(
                    success=False,
                    error=f"First frame not found: {first_frame_path}"
                )
            
            os.makedirs(ASSETS_DIR, exist_ok=True)
            
            logger.info(f"[Volcengine] Image to video: {prompt[:50]}...")
            
            # 构建内容
            content = [
                {
                    "type": "text",
                    "text": prompt
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": self._encode_image_to_base64_url(first_frame_path)
                    },
                    "role": "first_frame"
                }
            ]
            
            # 如果有尾帧
            if last_frame_path and os.path.exists(last_frame_path):
                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": self._encode_image_to_base64_url(last_frame_path)
                    },
                    "role": "last_frame"
                })
            
            # 创建任务
            create_result = self.client.content_generation.tasks.create(
                model=self.model,
                content=content,
                ratio=ratio,
                duration=duration,
                watermark=False,
            )
            
            task_id = create_result.id
            logger.info(f"[Volcengine] Task created: {task_id}")
            
            # 轮询等待结果
            result = self._poll_task(task_id)
            
            # 下载视频
            if result.get("video_url"):
                video_path = self._download_video(result["video_url"], filename)
                return VideoGenerationResult(
                    success=True,
                    video_path=video_path,
                    video_url=result["video_url"],
                    task_id=task_id,
                    duration=result.get("duration"),
                    resolution=result.get("resolution"),
                )
            
            return VideoGenerationResult(
                success=False,
                error="No video URL in response"
            )
            
        except Exception as e:
            logger.error(f"[Volcengine] Image to video failed: {e}")
            return VideoGenerationResult(success=False, error=str(e))

    def reference_to_video(
        self,
        prompt: str,
        filename: str,
        reference_paths: List[str],
        duration: int = 5,
        resolution: str = "720P",
        ratio: str = "16:9",
    ) -> VideoGenerationResult:
        """参考生视频：基于参考图片生成视频"""
        try:
            if not self.client:
                return VideoGenerationResult(
                    success=False,
                    error="volcenginesdkarkruntime not installed"
                )
            
            if not reference_paths:
                return VideoGenerationResult(
                    success=False,
                    error="At least one reference image is required"
                )
            
            # 验证所有参考图片存在
            for path in reference_paths:
                if not os.path.exists(path):
                    return VideoGenerationResult(
                        success=False,
                        error=f"Reference image not found: {path}"
                    )
            
            os.makedirs(ASSETS_DIR, exist_ok=True)
            
            logger.info(f"[Volcengine] Reference to video with {len(reference_paths)} images: {prompt[:50]}...")
            
            # 构建内容
            content = [
                {
                    "type": "text",
                    "text": prompt
                }
            ]
            
            # 添加参考图片
            for path in reference_paths[:4]:  # 最多4张
                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": self._encode_image_to_base64_url(path)
                    },
                    "role": "reference_image"
                })
            
            # 创建任务
            create_result = self.client.content_generation.tasks.create(
                model=self.model,
                content=content,
                ratio=ratio,
                duration=duration,
                watermark=False,
            )
            
            task_id = create_result.id
            logger.info(f"[Volcengine] Task created: {task_id}")
            
            # 轮询等待结果
            result = self._poll_task(task_id)
            
            # 下载视频
            if result.get("video_url"):
                video_path = self._download_video(result["video_url"], filename)
                return VideoGenerationResult(
                    success=True,
                    video_path=video_path,
                    video_url=result["video_url"],
                    task_id=task_id,
                    duration=result.get("duration"),
                    resolution=result.get("resolution"),
                )
            
            return VideoGenerationResult(
                success=False,
                error="No video URL in response"
            )
            
        except Exception as e:
            logger.error(f"[Volcengine] Reference to video failed: {e}")
            return VideoGenerationResult(success=False, error=str(e))
