#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
任务模型类
"""

import os
from typing import Optional


class Task:
    """任务类 - 用于管理单个处理任务的状态"""
    
    def __init__(self, task_id: int, product_image: str, img2img_prompt: str = ""):
        self.id = task_id
        self.product_image = product_image
        self.img2img_prompt = img2img_prompt
        self.pre_image1: Optional[str] = None
        self.pre_image2: Optional[str] = None
        self.pre_image3: Optional[str] = None
        self.pre_image4: Optional[str] = None
        self.selected_model_index: int = 1  # 默认选择第二个模特图（索引1）
        self.image_path: Optional[str] = None
        self.img2video_prompt: Optional[str] = None
        self.video_url: Optional[str] = None
        self.video_path: Optional[str] = None
        self.status: str = 'pending'  # pending, processing, completed, failed
    
    def get_selected_model_image(self) -> Optional[str]:
        """获取当前选中的模特图路径"""
        images = [self.pre_image1, self.pre_image2, self.pre_image3, self.pre_image4]
        if 0 <= self.selected_model_index < len(images):
            selected_image = images[self.selected_model_index]
            # 检查文件是否存在
            if selected_image and os.path.exists(selected_image):
                return selected_image
        return None
    
    def set_selected_model_index(self, index: int) -> bool:
        """设置选中的模特图索引并更新image_path"""
        if 0 <= index <= 3:
            self.selected_model_index = index
            self.image_path = self.get_selected_model_image()
            return True
        return False
    
    def get_model_images(self) -> list:
        """获取所有模特图片路径"""
        return [self.pre_image1, self.pre_image2, self.pre_image3, self.pre_image4]
    
    def set_model_image(self, index: int, image_path: str) -> bool:
        """设置指定索引的模特图片"""
        if 0 <= index <= 3:
            if index == 0:
                self.pre_image1 = image_path
            elif index == 1:
                self.pre_image2 = image_path
            elif index == 2:
                self.pre_image3 = image_path
            elif index == 3:
                self.pre_image4 = image_path
            
            # 如果设置的是当前选中的索引，更新image_path
            if index == self.selected_model_index:
                self.image_path = image_path
            return True
        return False
    
    def has_model_images(self) -> bool:
        """检查是否有模特图片"""
        return any([self.pre_image1, self.pre_image2, self.pre_image3, self.pre_image4])
    
    def has_selected_model_image(self) -> bool:
        """检查是否有选中的模特图片"""
        return self.get_selected_model_image() is not None
    
    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            'id': self.id,
            'product_image': self.product_image,
            'img2img_prompt': self.img2img_prompt,
            'pre_image1': self.pre_image1,
            'pre_image2': self.pre_image2,
            'pre_image3': self.pre_image3,
            'pre_image4': self.pre_image4,
            'selected_model_index': self.selected_model_index,
            'image_path': self.image_path,
            'img2video_prompt': self.img2video_prompt,
            'video_url': self.video_url,
            'video_path': self.video_path,
            'status': self.status
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Task':
        """从字典创建Task实例"""
        task = cls(
            task_id=data['id'],
            product_image=data['product_image'],
            img2img_prompt=data.get('img2img_prompt', '')
        )
        task.pre_image1 = data.get('pre_image1')
        task.pre_image2 = data.get('pre_image2')
        task.pre_image3 = data.get('pre_image3')
        task.pre_image4 = data.get('pre_image4')
        task.selected_model_index = data.get('selected_model_index', 0)
        task.image_path = data.get('image_path')
        task.img2video_prompt = data.get('img2video_prompt')
        task.video_url = data.get('video_url')
        task.video_path = data.get('video_path')
        task.status = data.get('status', 'pending')
        return task
    
    def __repr__(self) -> str:
        return f"Task(id={self.id}, status={self.status}, product_image={os.path.basename(self.product_image) if self.product_image else None})" 