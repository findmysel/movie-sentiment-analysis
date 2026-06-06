"""
BERT情感分析模块
基于预训练的中文BERT模型进行情感分析
"""

import logging
import os
from datetime import datetime
from typing import Dict, List, Optional

# 尝试导入transformers和torch
try:
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("transformers或torch未安装，BERT模型将不可用")


class RuleBasedAnalyzer:
    """基于规则的情感分析器（降级方案）"""
    
    def __init__(self):
        self.positive_words = [
            "好", "棒", "喜欢", "爱", "精彩", "优秀", "推荐", "赞", "感人",
            "震撼", "经典", "值得", "满意", "享受", "美", "帅", "酷", "完美",
            "出色", "杰出", "卓越", "惊艳", "动人", "温暖", "治愈", "励志",
            "好看", "精品", "神作", "佳作", "绝佳", "一流", "顶级", "超赞",
            "感动", "泪目", "催泪", "温馨", "甜蜜", "浪漫", "有趣", "搞笑"
        ]
        
        self.negative_words = [
            "差", "烂", "糟", "讨厌", "失望", "浪费", "无聊", "枯燥", "乏味",
            "难看", "垃圾", "弱", "无趣", "尴尬", "令人失望", "不值", "后悔",
            "恶心", "愚蠢", "糟糕", "可怕", "恐怖", "悲伤", "痛苦", "愤怒",
            "厌恶", "恶劣", "坑", "雷", "烂片", "差评", "不好看", "无语",
            "崩溃", "难受", "不行", "太差", "很差", "极差", "最差", "渣"
        ]
    
    def analyze(self, text: str) -> Dict:
        """
        基于关键词的情感分析
        
        Args:
            text: 待分析的文本
            
        Returns:
            包含sentiment和confidence的字典
        """
        try:
            if not text or not text.strip():
                return {"sentiment": "neutral", "confidence": 0.5}
            
            text_lower = text.lower()
            
            positive_count = sum(1 for word in self.positive_words if word in text_lower)
            negative_count = sum(1 for word in self.negative_words if word in text_lower)
            
            total_matches = positive_count + negative_count
            
            if total_matches == 0:
                return {"sentiment": "neutral", "confidence": 0.5}
            
            if positive_count > negative_count:
                confidence = min(0.5 + (positive_count - negative_count) * 0.1, 0.95)
                return {"sentiment": "positive", "confidence": round(confidence, 2)}
            elif negative_count > positive_count:
                confidence = min(0.5 + (negative_count - positive_count) * 0.1, 0.95)
                return {"sentiment": "negative", "confidence": round(confidence, 2)}
            else:
                return {"sentiment": "neutral", "confidence": 0.6}
                
        except Exception as e:
            logging.error(f"规则分析失败: {str(e)}")
            return {"sentiment": "neutral", "confidence": 0.5}


class BertSentimentAnalyzer:
    """BERT情感分析器"""
    
    # 默认使用的中文情感分析模型
    DEFAULT_MODEL = "uer/roberta-base-finetuned-jd-binary-chinese"
    
    # 本地模型路径（相对于当前文件）
    LOCAL_MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "bert-chinese-sentiment")
    
    # 情感标签映射
    LABEL_MAP = {
        0: "negative",
        1: "positive",
        "LABEL_0": "negative",
        "LABEL_1": "positive",
        "negative": "negative",
        "positive": "positive",
        "neutral": "neutral"
    }
    
    def __init__(self, model_name: Optional[str] = None):
        """
        初始化BERT模型
        
        Args:
            model_name: 模型名称，默认使用中文情感分析模型
        """
        self.model_name = model_name or self.DEFAULT_MODEL
        self.model = None
        self.tokenizer = None
        self.device = None
        self.loaded = False
        self.error = None
        self.rule_analyzer = RuleBasedAnalyzer()
        
        # 模型状态
        self.status = {
            'loaded': False,
            'loading': False,
            'error': None,
            'model_name': self.model_name,
            'provider': 'BERT',
            'fallback_mode': False
        }
    
    def load_model(self) -> bool:
        """
        加载预训练模型（优先从本地加载，无需联网）
        
        Returns:
            是否加载成功
        """
        if not TRANSFORMERS_AVAILABLE:
            self.error = "transformers或torch库未安装"
            self.status['error'] = self.error
            logging.error(self.error)
            return False
        
        if self.loaded:
            return True
        
        self.status['loading'] = True
        
        try:
            logging.info(f"开始加载BERT模型...")
            
            # 设置设备
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            logging.info(f"使用设备: {self.device}")
            
            # 优先从本地路径加载模型（离线模式）
            model_path = self.LOCAL_MODEL_PATH
            if os.path.exists(model_path) and os.path.isdir(model_path):
                logging.info(f"从本地路径加载模型: {model_path}")
                self.tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
                self.model = AutoModelForSequenceClassification.from_pretrained(model_path, local_files_only=True)
                self.model_name = model_path
            else:
                # 如果本地不存在，尝试从网络下载
                logging.info(f"本地模型不存在，尝试从网络加载: {self.model_name}")
                self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                self.model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
            
            # 移动模型到设备
            self.model.to(self.device)
            self.model.eval()
            
            self.loaded = True
            self.status['loaded'] = True
            self.status['loading'] = False
            self.status['error'] = None
            self.status['model_name'] = self.model_name
            
            logging.info(f"BERT模型加载成功")
            return True
            
        except Exception as e:
            self.error = str(e)
            self.status['error'] = self.error
            self.status['loading'] = False
            logging.error(f"BERT模型加载失败: {self.error}")
            return False

    
    def analyze(self, text: str) -> Dict:
        """
        分析单条文本情感
        
        Args:
            text: 待分析的文本
            
        Returns:
            包含sentiment和confidence字段的字典
            {"sentiment": "positive|neutral|negative", "confidence": 0.85, "method": "bert|rule"}
        """
        if not text or not text.strip():
            return {
                "sentiment": "neutral",
                "confidence": 0.5,
                "method": "rule"
            }
        
        # 如果模型未加载，尝试加载
        if not self.loaded:
            if not self.load_model():
                # 降级到规则分析
                result = self.rule_analyzer.analyze(text)
                result["method"] = "rule (fallback)"
                self.status['fallback_mode'] = True
                return result
        
        try:
            # 使用BERT模型进行推理
            with torch.no_grad():
                # 对文本进行编码
                inputs = self.tokenizer(
                    text,
                    return_tensors="pt",
                    truncation=True,
                    max_length=512,
                    padding=True
                )
                
                # 移动到设备
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
                
                # 模型推理
                outputs = self.model(**inputs)
                logits = outputs.logits
                
                # 计算概率
                probabilities = torch.softmax(logits, dim=-1)
                predicted_class = torch.argmax(probabilities, dim=-1).item()
                confidence = probabilities[0][predicted_class].item()
                
                # 映射标签
                sentiment = self._map_label(predicted_class)
                
                # 如果是二分类模型，根据置信度判断是否为中性
                if confidence < 0.6:
                    sentiment = "neutral"
                
                return {
                    "sentiment": sentiment,
                    "confidence": round(confidence, 4),
                    "method": "bert"
                }
                
        except Exception as e:
            logging.error(f"BERT推理失败: {str(e)}")
            # 降级到规则分析
            result = self.rule_analyzer.analyze(text)
            result["method"] = "rule (fallback)"
            self.status['fallback_mode'] = True
            self.status['error'] = str(e)
            return result
    
    def analyze_batch(self, texts: List[str]) -> List[Dict]:
        """
        批量分析多条文本
        
        Args:
            texts: 待分析的文本列表
            
        Returns:
            分析结果列表，每个元素包含sentiment和confidence字段
        """
        if not texts:
            return []
        
        results = []
        
        # 如果模型未加载，尝试加载
        if not self.loaded:
            if not self.load_model():
                # 降级到规则分析
                for text in texts:
                    result = self.rule_analyzer.analyze(text)
                    result["method"] = "rule (fallback)"
                    result["text"] = text[:100] + "..." if len(text) > 100 else text
                    results.append(result)
                self.status['fallback_mode'] = True
                return results
        
        try:
            # 批量处理
            with torch.no_grad():
                # 过滤空文本
                valid_texts = []
                valid_indices = []
                
                for i, text in enumerate(texts):
                    if text and text.strip():
                        valid_texts.append(text)
                        valid_indices.append(i)
                
                # 初始化结果列表
                results = [None] * len(texts)
                
                # 处理空文本
                for i in range(len(texts)):
                    if i not in valid_indices:
                        results[i] = {
                            "sentiment": "neutral",
                            "confidence": 0.5,
                            "method": "rule",
                            "text": texts[i][:100] if texts[i] else ""
                        }
                
                if not valid_texts:
                    return results
                
                # 批量编码
                inputs = self.tokenizer(
                    valid_texts,
                    return_tensors="pt",
                    truncation=True,
                    max_length=512,
                    padding=True
                )
                
                # 移动到设备
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
                
                # 模型推理
                outputs = self.model(**inputs)
                logits = outputs.logits
                
                # 计算概率
                probabilities = torch.softmax(logits, dim=-1)
                predicted_classes = torch.argmax(probabilities, dim=-1)
                
                # 处理每个结果
                for idx, (orig_idx, text) in enumerate(zip(valid_indices, valid_texts)):
                    predicted_class = predicted_classes[idx].item()
                    confidence = probabilities[idx][predicted_class].item()
                    
                    sentiment = self._map_label(predicted_class)
                    
                    # 如果置信度较低，标记为中性
                    if confidence < 0.6:
                        sentiment = "neutral"
                    
                    results[orig_idx] = {
                        "sentiment": sentiment,
                        "confidence": round(confidence, 4),
                        "method": "bert",
                        "text": text[:100] + "..." if len(text) > 100 else text
                    }
                
                return results
                
        except Exception as e:
            logging.error(f"BERT批量推理失败: {str(e)}")
            # 降级到规则分析
            results = []
            for text in texts:
                result = self.rule_analyzer.analyze(text)
                result["method"] = "rule (fallback)"
                result["text"] = text[:100] + "..." if len(text) > 100 else text
                results.append(result)
            self.status['fallback_mode'] = True
            self.status['error'] = str(e)
            return results
    
    def _map_label(self, label) -> str:
        """
        映射模型输出标签到标准情感标签
        
        Args:
            label: 模型输出的标签（可能是整数或字符串）
            
        Returns:
            标准情感标签: positive, negative, neutral
        """
        if label in self.LABEL_MAP:
            return self.LABEL_MAP[label]
        
        # 尝试从模型配置获取标签
        if hasattr(self.model, 'config') and hasattr(self.model.config, 'id2label'):
            label_str = self.model.config.id2label.get(label, "neutral")
            if label_str.lower() in ['positive', 'pos', '1', 'good']:
                return "positive"
            elif label_str.lower() in ['negative', 'neg', '0', 'bad']:
                return "negative"
        
        return "neutral"
    
    def get_status(self) -> Dict:
        """
        获取模型状态
        
        Returns:
            模型状态字典
        """
        return {
            'loaded': self.loaded,
            'loading': self.status.get('loading', False),
            'error': self.error,
            'model_name': self.model_name,
            'provider': 'BERT',
            'fallback_mode': self.status.get('fallback_mode', False),
            'device': str(self.device) if self.device else 'N/A',
            'attempts': self.status.get('attempts', 0),
            'last_attempt_time': self.status.get('last_attempt_time'),
            'speed': '约 0.5 秒/条'
        }
    
    def reload(self):
        """
        重新加载模型
        """
        self.loaded = False
        self.error = None
        self.status['loading'] = True
        self.status['attempts'] = self.status.get('attempts', 0) + 1
        self.status['last_attempt_time'] = datetime.now().isoformat()
        
        try:
            self._load_model()
            self.status['loading'] = False
        except Exception as e:
            self.status['loading'] = False
            self.error = str(e)
            logging.error(f"重新加载模型失败: {e}")


# 全局单例实例
_analyzer_instance: Optional[BertSentimentAnalyzer] = None


def get_sentiment_analyzer() -> BertSentimentAnalyzer:
    """
    获取情感分析器单例实例
    
    Returns:
        BertSentimentAnalyzer实例
    """
    global _analyzer_instance
    if _analyzer_instance is None:
        _analyzer_instance = BertSentimentAnalyzer()
    return _analyzer_instance


def analyze_sentiment_bert(text: str) -> Dict:
    """
    使用BERT模型分析单条文本情感（便捷函数）
    
    Args:
        text: 待分析的文本
        
    Returns:
        分析结果字典
    """
    analyzer = get_sentiment_analyzer()
    return analyzer.analyze(text)


def analyze_sentiment_batch(texts: List[str]) -> List[Dict]:
    """
    使用BERT模型批量分析文本情感（便捷函数）
    
    Args:
        texts: 待分析的文本列表
        
    Returns:
        分析结果列表
    """
    analyzer = get_sentiment_analyzer()
    return analyzer.analyze_batch(texts)
