"""
视频生成工具
包括文生视频、图生视频、参考生视频功能
"""

import logging
import os
import time
from typing import Annotated, Optional, List

from langchain_core.tools import tool

from src.service.video.factory import VideoFactory
from .decorators import log_io

logger = logging.getLogger(__name__)

ASSETS_DIR = "assets"


@tool
@log_io
def text_to_video_tool(
    prompt: Annotated[str, "The text description of the video to generate."],
    filename: Annotated[str, "The filename to save the generated video as (e.g., 'output.mp4')."],
    duration: Annotated[Optional[int], "Video duration in seconds (2-15). Default is 5."] = 5,
    resolution: Annotated[Optional[str], "Video resolution: 480P, 720P, or 1080P. Default is 720P."] = "720P",
    ratio: Annotated[Optional[str], "Aspect ratio: 16:9, 9:16, 1:1, etc. Default is 16:9."] = "16:9"
):
    """Generate video from text description.
    
    Use this tool to create videos based on text prompts. The AI will generate
    a video that matches the description.
    
    Examples:
    - "一只猫在草地上奔跑，阳光明媚"
    - "城市夜景，霓虹灯闪烁，车流穿梭"
    - "A girl walking on the beach at sunset"
    """
    provider = VideoFactory.get_t2v_provider()
    if not provider:
        return "Error: No text-to-video model configured. Please configure in Admin Panel."
    
    # 确保文件名有扩展名
    if not filename.endswith('.mp4'):
        filename = filename.rsplit('.', 1)[0] + '.mp4' if '.' in filename else filename + '.mp4'
    
    result = provider.text_to_video(
        prompt=prompt,
        filename=filename,
        duration=duration or 5,
        resolution=resolution or "720P",
        ratio=ratio or "16:9",
    )
    
    time.sleep(0.5)
    return result.message


@tool
@log_io
def image_to_video_tool(
    prompt: Annotated[str, "The text description of the video motion/action."],
    filename: Annotated[str, "The filename to save the generated video as (e.g., 'output.mp4')."],
    first_frame_path: Annotated[str, "Path to the first frame image."],
    last_frame_path: Annotated[Optional[str], "Path to the last frame image (optional, for keyframe mode)."] = None,
    duration: Annotated[Optional[int], "Video duration in seconds (2-15). Default is 5."] = 5,
    resolution: Annotated[Optional[str], "Video resolution: 480P, 720P, or 1080P. Default is 720P."] = "720P",
):
    """Generate video from image(s).
    
    Use this tool to create videos based on one or two keyframe images.
    
    Modes:
    1. Single image mode: Provide first_frame_path only. The video will animate from this image.
    2. Keyframe mode: Provide both first_frame_path and last_frame_path. The video will 
       transition smoothly from the first frame to the last frame.
    
    Examples:
    - Single image: "女孩睁开眼睛，微笑着看向镜头" with first_frame_path="girl.png"
    - Keyframe: "镜头360度环绕" with first_frame_path="front.png", last_frame_path="back.png"
    """
    provider = VideoFactory.get_i2v_provider()
    if not provider:
        return "Error: No image-to-video model configured. Please configure in Admin Panel."
    
    if not first_frame_path:
        return "Error: first_frame_path is required."
    
    if not os.path.exists(first_frame_path):
        return f"Error: First frame image not found at {first_frame_path}"
    
    if last_frame_path and not os.path.exists(last_frame_path):
        return f"Error: Last frame image not found at {last_frame_path}"
    
    # 确保文件名有扩展名
    if not filename.endswith('.mp4'):
        filename = filename.rsplit('.', 1)[0] + '.mp4' if '.' in filename else filename + '.mp4'
    
    result = provider.image_to_video(
        prompt=prompt,
        filename=filename,
        first_frame_path=first_frame_path,
        last_frame_path=last_frame_path,
        duration=duration or 5,
        resolution=resolution or "720P",
    )
    
    time.sleep(0.5)
    return result.message


@tool
@log_io
def reference_to_video_tool(
    prompt: Annotated[str, "The text description of the video scene/action."],
    filename: Annotated[str, "The filename to save the generated video as (e.g., 'output.mp4')."],
    reference_paths: Annotated[List[str], "List of reference image/video paths (1-4 items)."],
    duration: Annotated[Optional[int], "Video duration in seconds (5 or 10). Default is 5."] = 5,
    resolution: Annotated[Optional[str], "Video resolution: 720P or 1080P. Default is 720P."] = "720P",
):
    """Generate video based on reference images/videos.
    
    Use this tool to create videos that maintain consistency with reference materials.
    The model will extract key features from the references and generate a video
    that preserves the visual style, characters, or objects.
    
    Use cases:
    - Character consistency: Generate videos with the same character in different scenes
    - Style transfer: Apply visual style from reference images to generated video
    - Object preservation: Keep specific objects consistent across the video
    
    Examples:
    - "[图1]的男生和[图2]的小狗在公园里玩耍" with reference_paths=["boy.png", "dog.png"]
    - "角色在海边散步，夕阳西下" with reference_paths=["character_video.mp4"]
    
    Note: Use [图1], [图2], etc. in prompt to reference specific images in order.
    """
    provider = VideoFactory.get_r2v_provider()
    if not provider:
        return "Error: No reference-to-video model configured. Please configure in Admin Panel."
    
    if not reference_paths:
        return "Error: At least one reference path is required."
    
    # 验证所有参考文件存在
    for path in reference_paths:
        if not os.path.exists(path):
            return f"Error: Reference file not found at {path}"
    
    # 确保文件名有扩展名
    if not filename.endswith('.mp4'):
        filename = filename.rsplit('.', 1)[0] + '.mp4' if '.' in filename else filename + '.mp4'
    
    result = provider.reference_to_video(
        prompt=prompt,
        filename=filename,
        reference_paths=reference_paths[:4],  # 最多4个参考
        duration=duration or 5,
        resolution=resolution or "720P",
    )
    
    time.sleep(0.5)
    return result.message
