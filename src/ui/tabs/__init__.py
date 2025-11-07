#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UI标签页模块
包含各种功能标签页
"""

from .data_crawl_tab import DataCrawlTab
from .data_filter_tab import DataFilterTab
from .data_extraction_tab import DataExtractionTab
from .video_process_tab import VideoProcessTab
from .motion_extraction_tab import MotionExtractionTab
from .settings_tab import SettingsTab

__all__ = [
    'DataCrawlTab',
    'DataFilterTab',
    'DataExtractionTab',
    'VideoProcessTab',
    'MotionExtractionTab',
    'SettingsTab'
]