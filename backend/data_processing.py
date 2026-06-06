"""
数据采集与预处理模块

提供文本清洗、评论去重等数据处理功能。
Requirements: 2.3, 2.4
"""

import re
import hashlib
import logging
from typing import List, Dict, Optional, Set
from html import unescape

logger = logging.getLogger(__name__)


def clean_text(text: str) -> str:
    """
    清洗文本数据，去除HTML标签、特殊字符和多余空白。
    
    Args:
        text: 原始文本
        
    Returns:
        清洗后的文本
        
    Requirements: 2.3
    """
    if not text:
        return ""
    
    if not isinstance(text, str):
        text = str(text)
    
    # 1. 解码HTML实体 (如 &amp; -> &, &lt; -> <)
    text = unescape(text)
    
    # 2. 去除HTML标签
    # 使用正则表达式匹配所有HTML标签
    text = re.sub(r'<[^>]+>', '', text)
    
    # 3. 去除HTML注释
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
    
    # 4. 去除script和style标签及其内容
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
    
    # 5. 去除URL链接
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'www\.\S+', '', text)
    
    # 6. 去除特殊字符（保留中文、英文、数字和基本标点）
    # 保留中文字符、英文字母、数字、常用中文标点和英文标点
    text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s，。！？、；：""''（）【】《》.,!?;:\'\"\\(\\)\\[\\]]', '', text)
    
    # 7. 将多个连续空白字符（包括空格、制表符、换行符）替换为单个空格
    text = re.sub(r'\s+', ' ', text)
    
    # 8. 去除首尾空白
    text = text.strip()
    
    return text


def compute_content_hash(content: str) -> str:
    """
    计算文本内容的哈希值，用于去重。
    
    Args:
        content: 文本内容
        
    Returns:
        内容的MD5哈希值
    """
    if not content:
        return ""
    
    # 先清洗文本再计算哈希，确保相似内容能被识别
    cleaned = clean_text(content).lower()
    return hashlib.md5(cleaned.encode('utf-8')).hexdigest()


def deduplicate_comments(comments: List[Dict]) -> List[Dict]:
    """
    对评论列表进行去重，基于内容哈希去重。
    
    Args:
        comments: 评论列表，每个评论是包含'content'字段的字典
        
    Returns:
        去重后的评论列表
        
    Requirements: 2.4
    """
    if not comments:
        return []
    
    seen_hashes: Set[str] = set()
    unique_comments: List[Dict] = []
    
    for comment in comments:
        content = comment.get('content', '')
        if not content:
            continue
            
        content_hash = compute_content_hash(content)
        
        if content_hash and content_hash not in seen_hashes:
            seen_hashes.add(content_hash)
            unique_comments.append(comment)
        else:
            logger.debug(f"发现重复评论，已跳过: {content[:50]}...")
    
    return unique_comments


def is_duplicate_comment(content: str, existing_hashes: Set[str]) -> bool:
    """
    检查评论是否与已有评论重复。
    
    Args:
        content: 评论内容
        existing_hashes: 已有评论的哈希值集合
        
    Returns:
        True 如果是重复评论，False 否则
        
    Requirements: 2.4
    """
    if not content:
        return True  # 空内容视为重复
    
    content_hash = compute_content_hash(content)
    return content_hash in existing_hashes


def get_existing_comment_hashes(cursor, movie_id: Optional[int] = None) -> Set[str]:
    """
    从数据库获取已有评论的哈希值集合。
    
    Args:
        cursor: 数据库游标
        movie_id: 可选的电影ID，如果指定则只获取该电影的评论哈希
        
    Returns:
        已有评论内容的哈希值集合
    """
    hashes: Set[str] = set()
    
    try:
        if movie_id:
            cursor.execute("SELECT content FROM comments WHERE movie_id = %s", (movie_id,))
        else:
            cursor.execute("SELECT content FROM comments")
        
        for row in cursor.fetchall():
            content = row['content'] if isinstance(row, dict) else row[0]
            if content:
                content_hash = compute_content_hash(content)
                if content_hash:
                    hashes.add(content_hash)
    except Exception as e:
        logger.error(f"获取已有评论哈希失败: {str(e)}")
    
    return hashes


def clean_and_validate_comment(content: str, min_length: int = 5, max_length: int = 1000) -> Optional[str]:
    """
    清洗并验证评论内容。
    
    Args:
        content: 原始评论内容
        min_length: 最小长度要求
        max_length: 最大长度限制
        
    Returns:
        清洗后的评论内容，如果不符合要求则返回None
    """
    if not content:
        return None
    
    cleaned = clean_text(content)
    
    if len(cleaned) < min_length:
        logger.debug(f"评论内容过短（{len(cleaned)}字符），已跳过")
        return None
    
    if len(cleaned) > max_length:
        logger.debug(f"评论内容过长（{len(cleaned)}字符），已截断")
        cleaned = cleaned[:max_length]
    
    return cleaned
