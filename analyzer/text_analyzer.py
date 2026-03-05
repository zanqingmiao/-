"""
文本分析模块：关键词提取、词频统计
"""
import re
from collections import Counter
from typing import Dict, List, Tuple

import jieba
import jieba.analyse


class TextAnalyzer:
    """文本分析器"""
    
    def __init__(self):
        # 停用词列表
        self.stopwords = self._load_stopwords()
    
    def _load_stopwords(self) -> set:
        """加载停用词"""
        # 常见中文停用词
        stopwords = {
            "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一", "一个",
            "上", "也", "很", "到", "说", "要", "去", "你", "会", "着", "没有", "看", "好",
            "自己", "这", "那", "里", "就是", "为", "能", "他", "她", "它", "们", "这个",
            "那个", "什么", "怎么", "可以", "但是", "因为", "所以", "如果", "这样", "那样",
            "已经", "还是", "只是", "或者", "而且", "但", "与", "及", "等", "等等"
        }
        return stopwords
    
    def extract_keywords(self, text: str, top_k: int = 20) -> List[Tuple[str, float]]:
        """
        提取关键词（使用TF-IDF）
        :param text: 文本内容
        :param top_k: 返回前K个关键词
        :return: [(关键词, 权重), ...]
        """
        if not text:
            return []
        
        # 使用jieba的TF-IDF提取
        keywords = jieba.analyse.extract_tags(
            text,
            topK=top_k,
            withWeight=True,
            allowPOS=('n', 'nr', 'ns', 'nt', 'nz', 'v', 'vn', 'a')  # 名词、动词、形容词
        )
        return keywords
    
    def word_frequency(self, text: str, top_k: int = 50) -> List[Tuple[str, int]]:
        """
        词频统计
        :param text: 文本内容
        :param top_k: 返回前K个高频词
        :return: [(词语, 频次), ...]
        """
        if not text:
            return []
        
        # 分词
        words = jieba.cut(text)
        
        # 过滤停用词和单字
        filtered_words = [
            w for w in words
            if len(w) >= 2 and w not in self.stopwords and not re.match(r'^[\d\s\W]+$', w)
        ]
        
        # 统计词频
        counter = Counter(filtered_words)
        return counter.most_common(top_k)
    
    def analyze_intro(self, intro: str) -> Dict:
        """
        分析小说简介
        :param intro: 简介文本
        :return: 分析结果
        """
        if not intro:
            return {
                "char_count": 0,
                "keywords": [],
                "word_freq": []
            }
        
        return {
            "char_count": len(intro),
            "keywords": self.extract_keywords(intro, top_k=10),
            "word_freq": self.word_frequency(intro, top_k=20)
        }
    
    def batch_analyze_intros(self, intros: List[str]) -> Dict:
        """
        批量分析多个简介，找出共同特征
        :param intros: 简介列表
        :return: 汇总分析结果
        """
        all_text = "\n".join([intro for intro in intros if intro])
        
        return {
            "total_chars": len(all_text),
            "total_intros": len(intros),
            "keywords": self.extract_keywords(all_text, top_k=30),
            "word_freq": self.word_frequency(all_text, top_k=50)
        }
