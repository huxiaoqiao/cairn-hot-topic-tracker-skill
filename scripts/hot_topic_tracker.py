#!/usr/bin/env python3
"""
Multi-platform hot topic tracker skill for OpenClaw.
Fetches top 20 hot topics from Weibo, Toutiao, and Baidu Index,
classifies them, and provides structured JSON output with trend analysis.
"""

import requests
import time
import random
import json
import re
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class HotTopic:
    """Dataclass representing a single hot topic"""
    title: str
    platform: str
    rank: int
    heat: int
    heat_ratio: float  # 0-100 popularity score
    category: str
    trend: str  # rising, stable, falling
    trend_change: float  # % change from previous period
    url: str
    source: str
    timestamp: str

@dataclass
class HotTopicResult:
    """Container for all hot topic results"""
    fetch_time: str
    platform_counts: Dict[str, int]
    categories: List[str]
    top_topics: List[HotTopic]
    trending_tags: List[str]
    metadata: Dict[str, Any]

class HotTopicFetcher:
    """Base class for platform-specific hot topic fetchers"""
    
    def __init__(self, headers: Optional[Dict[str, str]] = None, 
                 rate_limit_delay: float = 0.5, max_retries: int = 3):
        self.headers = headers or {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'
        }
        self.rate_limit_delay = rate_limit_delay
        self.max_retries = max_retries
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        # Common category mapping
        self.category_mapping = {
            '科技': ['ai', '人工智能', '芯片', '互联网', '产品', '技术', '研发', '开源'],
            '商业': ['融资', '上市', '财报', '股价', '投资', '创业', '企业', '公司'],
            '社会': ['政策', '民生', '灾害', '事故', '疫情', '医疗', '教育', '就业'],
            '娱乐': ['明星', '电影', '综艺', '音乐', '游戏', '演唱会', '选秀', '网红'],
            '体育': ['世界杯', '奥运会', '足球', '篮球', '运动员', '比赛', '冠军'],
            '生活': ['美食', '旅游', '时尚', '家居', '母婴', '宠物', '健身'],
            '国际': ['外交', '战争', '制裁', '选举', '领导人', '国际关系'],
            '政治': ['政府', '法律', '选举', '领导人', '政策', '议会'],
            '汽车': ['新车', '新能源', '试驾', '车展', '自动驾驶'],
            '房产': ['房价', '买房', '租房', '物业', '装修', '房贷'],
            '教育': ['考研', '高考', '留学', '培训', '学校', '毕业'],
            '健康': ['疫情', '医疗', '养生', '疾病', '药品', '疫苗'],
            '财经': ['股市', '基金', '理财', '保险', '银行', '消费'],
            '文化': ['历史', '文物', '非遗', '文学', '艺术', '博物馆'],
            '其他': []
        }
        
        # Topic trend keywords
        self.trend_keywords = {
            'rising': ['突发', '紧急', '刚刚', '快讯', '最新', '震惊', '热搜', '热榜', '爆'],
            'falling': ['争议', '下架', '道歉', '回应', '后续', '反转', '辟谣']
        }

    def _make_request(self, url: str, method: str = 'GET', **kwargs) -> Optional[requests.Response]:
        """Make HTTP request with retry logic for rate limits and network errors"""
        retry_count = 0
        while retry_count < self.max_retries:
            try:
                # Add random jitter to avoid rate limiting
                time.sleep(self.rate_limit_delay + random.uniform(0, 0.5))
                
                response = self.session.request(method, url, timeout=15, **kwargs)
                response.raise_for_status()
                return response
            except requests.exceptions.RequestException as e:
                retry_count += 1
                wait_time = 2 ** (retry_count - 1) + random.uniform(0, 1)
                logger.warning(f"Request failed (attempt {retry_count}/{self.max_retries}): {str(e)}")
                if retry_count < self.max_retries:
                    logger.info(f"Retrying in {wait_time:.1f} seconds...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Max retries exceeded for {url}")
                    return None

    def _detect_category(self, title: str) -> str:
        """Auto-detect topic category from title text"""
        title_lower = title.lower()
        for category, keywords in self.category_mapping.items():
            for keyword in keywords:
                if keyword in title_lower:
                    return category
        return '其他'

    def _detect_trend(self, title: str, heat_rank: int, previous_rank: Optional[int] = None) -> tuple[str, float]:
        """Detect topic trend (rising/stable/falling) based on keywords and rank changes"""
        # Check for keywords
        trend = 'stable'
        trend_change = 0.0
        
        for keyword in self.trend_keywords['rising']:
            if keyword in title:
                trend = 'rising'
                break
                
        for keyword in self.trend_keywords['falling']:
            if keyword in title:
                trend = 'falling'
                break
                
        # If we have previous rank data, calculate trend change
        if previous_rank is not None:
            if previous_rank > heat_rank:  # Rank improved (lower number = higher rank)
                trend = 'rising'
                trend_change = (previous_rank - heat_rank) / previous_rank * 100
            elif previous_rank < heat_rank:  # Rank dropped
                trend = 'falling'
                trend_change = (heat_rank - previous_rank) / previous_rank * 100
            else:
                trend = 'stable'
                trend_change = 0.0
        
        return trend, round(trend_change, 1)

    def fetch_weibo_hot(self, limit: int = 20) -> List[HotTopic]:
        """Fetch top hot topics from Weibo"""
        topics = []
        try:
            # Weibo hot search API (public endpoint)
            url = "https://weibo.com/ajax/side/hotSearch"
            
            response = self._make_request(url)
            if not response:
                logger.warning("Failed to fetch Weibo hot topics")
                return topics
                
            data = response.json()
            if not data or 'data' not in data or 'realtime' not in data['data']:
                logger.warning("Invalid Weibo API response format")
                return topics
                
            realtime_list = data['data']['realtime'][:limit]
            
            for idx, item in enumerate(realtime_list, 1):
                try:
                    title = item.get('word', '')
                    if not title:
                        continue
                        
                    # Remove any HTML entities or special characters
                    title = re.sub(r'&lt;[^&gt;]+&gt;', '', title)
                    
                    # Calculate heat score
                    num = item.get('num', 0)
                    heat_score = int(num) if str(num).isdigit() else 0
                    heat_ratio = min(heat_score / 100000, 100)  # Scale to 0-100
                    
                    # Get category
                    category = self._detect_category(title)
                    
                    # Get trend
                    trend, trend_change = self._detect_trend(title, idx)
                    
                    topic_url = f"https://s.weibo.com/weibo?q={requests.utils.quote(title)}"
                    
                    topics.append(HotTopic(
                        title=title,
                        platform='weibo',
                        rank=idx,
                        heat=heat_score,
                        heat_ratio=round(heat_ratio, 2),
                        category=category,
                        trend=trend,
                        trend_change=trend_change,
                        url=topic_url,
                        source='Weibo热榜',
                        timestamp=datetime.now().isoformat()
                    ))
                except Exception as e:
                    logger.warning(f"Error processing Weibo topic {idx}: {str(e)}")
                    continue
                    
            logger.info(f"Successfully fetched {len(topics)} Weibo hot topics")
        except Exception as e:
            logger.error(f"Unexpected error fetching Weibo hot topics: {str(e)}")
            
        return topics

    def fetch_toutiao_hot(self, limit: int = 20) -> List[HotTopic]:
        """Fetch top hot topics from Toutiao"""
        topics = []
        try:
            # Toutiao hot search API (public endpoint)
            url = "https://www.toutiao.com/api/pc/hot/board/"
            
            response = self._make_request(url)
            if not response:
                logger.warning("Failed to fetch Toutiao hot topics")
                return topics
                
            data = response.json()
            if not data or 'data' not in data:
                logger.warning("Invalid Toutiao API response format")
                return topics
                
            hot_list = data['data'][:limit]
            
            for idx, item in enumerate(hot_list, 1):
                try:
                    title = item.get('Title', '')
                    if not title:
                        continue
                        
                    # Get heat score
                    hot_value = item.get('HotValue', 0)
                    heat_ratio = min(int(hot_value) / 10000, 100)
                    
                    # Get category
                    category = self._detect_category(title)
                    
                    # Get trend
                    trend, trend_change = self._detect_trend(title, idx)
                    
                    topic_url = f"https://www.toutiao.com/search/?keyword={requests.utils.quote(title)}"
                    
                    topics.append(HotTopic(
                        title=title,
                        platform='toutiao',
                        rank=idx,
                        heat=int(hot_value),
                        heat_ratio=round(heat_ratio, 2),
                        category=category,
                        trend=trend,
                        trend_change=trend_change,
                        url=topic_url,
                        source='今日头条热搜',
                        timestamp=datetime.now().isoformat()
                    ))
                except Exception as e:
                    logger.warning(f"Error processing Toutiao topic {idx}: {str(e)}")
                    continue
                    
            logger.info(f"Successfully fetched {len(topics)} Toutiao hot topics")
        except Exception as e:
            logger.error(f"Unexpected error fetching Toutiao hot topics: {str(e)}")
            
        return topics

    def fetch_baidu_hot(self, limit: int = 20) -> List[HotTopic]:
        """Fetch top rising search terms from Baidu Index"""
        topics = []
        try:
            # Baidu hot search (public endpoint)
            url = "https://top.baidu.com/board?tab=realtime"
            
            response = self._make_request(url)
            if not response:
                logger.warning("Failed to fetch Baidu hot topics")
                return topics
                
            # Parse HTML response (simplified parsing)
            html = response.text
            
            # Extract hot search items (simplified - note: production code should use proper parsing)
            # This is a simplified implementation for demonstration purposes
            pattern = r'"word":"([^"]+)".*?"hot":(\d+)'
            matches = re.findall(pattern, html, re.DOTALL)
            
            for idx, (title, hot_value) in enumerate(matches[:limit], 1):
                try:
                    # Clean title
                    title = title.replace('\\', '')
                    
                    heat_ratio = min(int(hot_value) / 100000, 100)
                    category = self._detect_category(title)
                    trend, trend_change = self._detect_trend(title, idx)
                    
                    topic_url = f"https://www.baidu.com/s?wd={requests.utils.quote(title)}"
                    
                    topics.append(HotTopic(
                        title=title,
                        platform='baidu',
                        rank=idx,
                        heat=int(hot_value),
                        heat_ratio=round(heat_ratio, 2),
                        category=category,
                        trend=trend,
                        trend_change=trend_change,
                        url=topic_url,
                        source='百度热搜',
                        timestamp=datetime.now().isoformat()
                    ))
                except Exception as e:
                    logger.warning(f"Error processing Baidu topic {idx}: {str(e)}")
                    continue
                    
            logger.info(f"Successfully fetched {len(topics)} Baidu hot topics")
        except Exception as e:
            logger.error(f"Unexpected error fetching Baidu hot topics: {str(e)}")
            
        return topics

    def aggregate_topics(self, weibo_topics: List[HotTopic], 
                        toutiao_topics: List[HotTopic],
                        baidu_topics: List[HotTopic]) -> HotTopicResult:
        """Aggregate topics from multiple platforms and generate structured result"""
        all_topics = weibo_topics + toutiao_topics + baidu_topics
        
        # Combine duplicate topics across platforms
        topic_map = defaultdict(lambda: {
            'title': '',
            'platforms': set(),
            'max_heat': 0,
            'total_heat': 0,
            'avg_rank': 0,
            'categories': set(),
            'trends': defaultdict(int),
            'urls': []
        })
        
        for topic in all_topics:
            key = topic.title.lower()
            topic_map[key]['title'] = topic.title
            topic_map[key]['platforms'].add(topic.platform)
            topic_map[key]['max_heat'] = max(topic_map[key]['max_heat'], topic.heat)
            topic_map[key]['total_heat'] += topic.heat
            topic_map[key]['avg_rank'] = (topic_map[key]['avg_rank'] + topic.rank) / 2
            topic_map[key]['categories'].add(topic.category)
            topic_map[key]['trends'][topic.trend] += 1
            topic_map[key]['urls'].append(topic.url)
            
        # Create aggregated topics sorted by total heat
        aggregated_topics = []
        for key, data in sorted(topic_map.items(), key=lambda x: x[1]['total_heat'], reverse=True):
            # Determine main category (most common or first)
            main_category = next(iter(data['categories']))
            
            # Determine overall trend
            trend_counts = data['trends']
            overall_trend = max(trend_counts, key=trend_counts.get) if trend_counts else 'stable'
            
            # Calculate heat ratio (normalized across all platforms)
            max_total_heat = max(t['total_heat'] for t in topic_map.values()) if topic_map else 1
            heat_ratio = round((data['total_heat'] / max_total_heat) * 100, 2)
            
            aggregated_topics.append(HotTopic(
                title=data['title'],
                platform=','.join(data['platforms']),
                rank=len(aggregated_topics) + 1,
                heat=data['total_heat'],
                heat_ratio=heat_ratio,
                category=main_category,
                trend=overall_trend,
                trend_change=0.0,  # Overall trend change not calculated for aggregated
                url=data['urls'][0] if data['urls'] else '',
                source=','.join([t for t in ['weibo', 'toutiao', 'baidu'] if t in data['platforms']]),
                timestamp=datetime.now().isoformat()
            ))
            
        # Calculate summary statistics
        platform_counts = {
            'weibo': len(weibo_topics),
            'toutiao': len(toutiao_topics),
            'baidu': len(baidu_topics),
            'unique': len(aggregated_topics)
        }
        
        # Get unique categories
        all_categories = sorted(list(set(t.category for t in aggregated_topics)))
        
        # Get trending tags (most frequent keywords from top topics)
        trending_tags = []
        if aggregated_topics:
            # Extract keywords from top 10 topics
            top_titles = [t.title for t in aggregated_topics[:10]]
            keyword_count = defaultdict(int)
            for title in top_titles:
                words = re.findall(r'[\u4e00-\u9fa5]{2,4}', title)  # Extract 2-4 character Chinese words
                for word in words:
                    keyword_count[word] += 1
            trending_tags = [word for word, count