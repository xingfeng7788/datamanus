"""
阿里百炼万相视频生成服务实现
支持文生视频、图生视频（首帧/首尾帧）、参考生视频
"""

import os
import base64
import logging
import time
import traceback

import requests
import mimetypes
from typing import Optional, List
from http import HTTPStatus

from src.service.video.base import VideoProvider, VideoGenerationResult

logger = logging.getLogger(__name__)

ASSETS_DIR = "assets"


class DashscopeVideoProvider(VideoProvider):
    """阿里百炼万相视频服务提供者"""
    
    def __init__(self, config: dict):
        super().__init__(config)
        try:
            import dashscope
            from dashscope import VideoSynthesis
            dashscope.api_key = self.api_key
            if self.base_url:
                dashscope.base_http_api_url = self.base_url
            else:
                dashscope.base_http_api_url = 'https://dashscope.aliyuncs.com/api/v1'
            self.VideoSynthesis = VideoSynthesis
            self.dashscope = dashscope
        except ImportError:
            logger.warning("dashscope not installed")
            self.VideoSynthesis = None
            self.dashscope = None
    
    def _encode_image(self, file_path: str) -> str:
        """将图片编码为 Base64 格式"""
        mime_type, _ = mimetypes.guess_type(file_path)
        if not mime_type or not mime_type.startswith("image/"):
            mime_type = "image/png"
        
        with open(file_path, "rb") as image_file:
            encoded = base64.b64encode(image_file.read()).decode('utf-8')
        
        return f"data:{mime_type};base64,{encoded}"
    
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
            
            result = self.VideoSynthesis.fetch(
                api_key=self.api_key,
                task_id=task_id
            )
            
            status = result.output.task_status
            logger.info(f"Task {task_id} status: {status}")
            
            if status == 'SUCCEEDED':
                return {
                    "status": "succeeded",
                    "video_url": result.output.video_url,
                }
            elif status in ['FAILED', 'CANCELED']:
                error_msg = getattr(result.output, 'message', 'Unknown error')
                raise Exception(f"Task failed: {error_msg}")
            
            time.sleep(15)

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
            if not self.VideoSynthesis:
                return VideoGenerationResult(
                    success=False,
                    error="dashscope not installed"
                )
            
            os.makedirs(ASSETS_DIR, exist_ok=True)
            
            logger.info(f"[Dashscope] Text to video: {prompt[:50]}...")
            
            # 创建任务
            response = self.VideoSynthesis.async_call(
                api_key=self.api_key,
                model=self.model or 'wan2.6-t2v-flash',
                prompt=prompt,
                duration=duration,
                resolution=resolution,
                prompt_extend=True,
            )
            
            if response.status_code != HTTPStatus.OK:
                return VideoGenerationResult(
                    success=False,
                    error=f"Failed to create task: {response.message}"
                )
            
            task_id = response.output.task_id
            logger.info(f"[Dashscope] Task created: {task_id}")
            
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
                    duration=duration,
                    resolution=resolution,
                )
            
            return VideoGenerationResult(
                success=False,
                error="No video URL in response"
            )
            
        except Exception as e:
            logger.error(f"[Dashscope] Text to video failed: {e}")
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
            if not self.VideoSynthesis:
                return VideoGenerationResult(
                    success=False,
                    error="dashscope not installed"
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
            
            logger.info(f"[Dashscope] Image to video: {prompt[:50]}...")
            
            # 根据是否有尾帧选择不同的调用方式 - 使用本地文件路径 file:// 格式
            first_frame_url = f"file://{os.path.abspath(first_frame_path)}"
            
            if last_frame_path and os.path.exists(last_frame_path):
                # 首尾帧模式
                last_frame_url = f"file://{os.path.abspath(last_frame_path)}"
                response = self.VideoSynthesis.async_call(
                    api_key=self.api_key,
                    model=self.model or 'wan2.2-kf2v-flash',
                    prompt=prompt,
                    first_frame_url=first_frame_url,
                    last_frame_url=last_frame_url,
                    resolution=resolution,
                    prompt_extend=True,
                )
            else:
                # 单图模式
                response = self.VideoSynthesis.async_call(
                    api_key=self.api_key,
                    model=self.model or 'wan2.6-i2v-flash',
                    prompt=prompt,
                    img_url=first_frame_url,
                    duration=duration,
                    resolution=resolution,
                    prompt_extend=True,
                )
            
            if response.status_code != HTTPStatus.OK:
                return VideoGenerationResult(
                    success=False,
                    error=f"Failed to create task: {response.message}"
                )
            
            task_id = response.output.task_id
            logger.info(f"[Dashscope] Task created: {task_id}")
            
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
                    duration=duration,
                    resolution=resolution,
                )
            
            return VideoGenerationResult(
                success=False,
                error="No video URL in response"
            )
            
        except Exception as e:
            logger.error(f"[Dashscope] Image to video failed: {e}")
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
        """
        参考生视频：基于参考视频/图片生成视频
        
        万相限制：
        - 图像数量：0～5
        - 视频数量：0～3
        - 总数限制：图像 + 视频 ≤ 5
        """
        try:
            if not self.VideoSynthesis:
                return VideoGenerationResult(
                    success=False,
                    error="dashscope not installed"
                )
            
            if not reference_paths:
                return VideoGenerationResult(
                    success=False,
                    error="At least one reference is required"
                )
            
            # 分类图片和视频
            image_paths = []
            video_paths = []
            video_extensions = ['.mp4', '.mov', '.avi', '.mkv', '.webm']
            
            for path in reference_paths:
                if not os.path.exists(path):
                    return VideoGenerationResult(
                        success=False,
                        error=f"Reference not found: {path}"
                    )
                ext = os.path.splitext(path)[1].lower()
                if ext in video_extensions:
                    video_paths.append(path)
                else:
                    image_paths.append(path)
            
            # 验证数量限制
            if len(image_paths) > 5:
                return VideoGenerationResult(
                    success=False,
                    error=f"Too many images: {len(image_paths)}, max 5 allowed"
                )
            if len(video_paths) > 3:
                return VideoGenerationResult(
                    success=False,
                    error=f"Too many videos: {len(video_paths)}, max 3 allowed"
                )
            if len(image_paths) + len(video_paths) > 5:
                return VideoGenerationResult(
                    success=False,
                    error=f"Total references ({len(image_paths) + len(video_paths)}) exceeds limit of 5"
                )
            
            os.makedirs(ASSETS_DIR, exist_ok=True)
            
            logger.info(f"[Dashscope] Reference to video with {len(image_paths)} images, {len(video_paths)} videos: {prompt[:50]}...")
            
            # 构建参考URL列表 - 使用本地文件路径 file:// 格式
            ref_image_urls = [f"file://{os.path.abspath(p)}" for p in image_paths]
            ref_video_urls = [f"file://{os.path.abspath(p)}" for p in video_paths]
            
            # 根据参考类型选择调用方式
            if video_paths and not image_paths:
                # 仅视频参考
                if len(ref_video_urls) == 1:
                    response = self.VideoSynthesis.async_call(
                        api_key=self.api_key,
                        model=self.model or 'wan2.1-v2v-plus',
                        prompt=prompt,
                        video_url=ref_video_urls[0],
                        duration=duration,
                        resolution=resolution,
                        prompt_extend=True,
                    )
                else:
                    # 多视频参考 - 逐个传递
                    response = self.VideoSynthesis.async_call(
                        api_key=self.api_key,
                        model=self.model or 'wan2.1-v2v-plus',
                        prompt=prompt,
                        video_url=ref_video_urls,
                        duration=duration,
                        resolution=resolution,
                        prompt_extend=True,
                    )
            elif image_paths and not video_paths:
                # 仅图片参考
                if len(image_paths) == 1:
                    response = self.VideoSynthesis.async_call(
                        api_key=self.api_key,
                        model=self.model or 'wan2.6-i2v-flash',
                        prompt=prompt,
                        img_url=ref_image_urls[0],
                        duration=duration,
                        resolution=resolution,
                        prompt_extend=True,
                    )
                else:
                    # 多图参考 - 传递列表
                    response = self.VideoSynthesis.async_call(
                        api_key=self.api_key,
                        model=self.model or 'wan2.6-i2v-flash',
                        prompt=prompt,
                        img_url=ref_image_urls,
                        duration=duration,
                        resolution=resolution,
                        prompt_extend=True,
                    )
            else:
                # 混合参考（图片+视频）- 优先使用视频参考模型
                kwargs = {
                    "api_key": self.api_key,
                    "model": self.model or 'wan2.1-v2v-plus',
                    "prompt": prompt,
                    "duration": duration,
                    "resolution": resolution,
                    "prompt_extend": True,
                }
                # 添加视频参考
                if len(ref_video_urls) == 1:
                    kwargs["video_url"] = ref_video_urls[0]
                else:
                    kwargs["video_url"] = ref_video_urls
                # 添加图片参考
                if len(ref_image_urls) == 1:
                    kwargs["img_url"] = ref_image_urls[0]
                elif ref_image_urls:
                    kwargs["img_url"] = ref_image_urls
                
                response = self.VideoSynthesis.async_call(**kwargs)
            
            if response.status_code != HTTPStatus.OK:
                return VideoGenerationResult(
                    success=False,
                    error=f"Failed to create task: {response.message}"
                )
            
            task_id = response.output.task_id
            logger.info(f"[Dashscope] Task created: {task_id}")
            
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
                    duration=duration,
                    resolution=resolution,
                )
            
            return VideoGenerationResult(
                success=False,
                error="No video URL in response"
            )
            
        except Exception as e:
            logger.error(traceback.format_exc())
            logger.error(f"[Dashscope] Reference to video failed: {e}")
            return VideoGenerationResult(success=False, error=str(e))
