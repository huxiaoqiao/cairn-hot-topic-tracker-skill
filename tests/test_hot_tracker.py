#!/usr/bin/env python3
"""
Unit tests for Hot Topic Tracker
"""

import sys
import os
import json
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.hot_topic_tracker import HotTopicFetcher, HotTopic

def test_category_detection():
    """Test auto category detection"""
    fetcher = HotTopicFetcher()
    
    # Test various categories
    assert fetcher._detect_category("人工智能新突破") == "科技"
    assert fetcher._detect_category("阿里巴巴发布新财报") == "商业"
    assert fetcher._detect_category("五一假期旅游数据公布") == "社会"
    assert fetcher._detect_category("某明星官宣恋情") == "娱乐"
    assert fetcher._detect_category("中国男足亚洲杯成绩") == "体育"
    assert fetcher._detect_category("春季养生注意事项") == "健康"
    assert fetcher._detect_category("美联储加息会议") == "国际"
    assert fetcher._detect_category("完全不相关的随机话题") == "其他"

def test_trend_detection():
    """Test trend detection logic"""
    fetcher = HotTopicFetcher()
    
    # Test keyword-based trend detection
    trend, change = fetcher._detect_trend("突发重大新闻！", 1)
    assert trend == "rising"
    assert change == 0.0
    
    trend, change = fetcher._detect_trend("某事件后续反转", 5)
    assert trend == "falling"
    
    trend, change = fetcher._detect_trend("普通话题", 3)
    assert trend == "stable"
    
    # Test rank-based trend detection
    trend, change = fetcher._detect_trend("话题", 5, previous_rank=10)
    assert trend == "rising"
    assert change == 50.0  # 上升50%
    
    trend, change = fetcher._detect_trend("话题", 10, previous_rank=5)
    assert trend == "falling"
    assert change == 100.0  # 下降100%
    
    trend, change = fetcher._detect_trend("话题", 5, previous_rank=5)
    assert trend == "stable"
    assert change == 0.0

def test_weibo_fetch():
    """Test Weibo hot topic fetching with mock data"""
    fetcher = HotTopicFetcher()
    
    # Mock API response
    mock_response = Mock()
    mock_response.json.return_value = {
        "data": {
            "realtime": [
                {"word": "测试话题1", "num": "1000000"},
                {"word": "测试话题2", "num": "900000"},
                {"word": "测试话题3", "num": "800000"},
                {"word": "&lt;span&gt;带标签的话题&lt;/span&gt;", "num": "700000"}
            ]
        }
    }
    mock_response.raise_for_status.return_value = None
    
    with patch.object(fetcher, '_make_request', return_value=mock_response):
        topics = fetcher.fetch_weibo_hot(limit=3)
        
        assert len(topics) == 3
        assert topics[0].title == "测试话题1"
        assert topics[0].platform == "weibo"
        assert topics[0].heat == 1000000
        assert topics[0].heat_ratio == 100.0  # 100万/1万 = 100
        assert topics[0].rank == 1
        
        # Test that HTML tags are stripped
        assert topics[2].title == "带标签的话题"

def test_toutiao_fetch():
    """Test Toutiao hot topic fetching with mock data"""
    fetcher = HotTopicFetcher()
    
    # Mock API response
    mock_response = Mock()
    mock_response.json.return_value = {
        "data": [
            {"Title": "头条话题1", "HotValue": 5000000},
            {"Title": "头条话题2", "HotValue": 4500000},
            {"Title": "头条话题3", "HotValue": 4000000}
        ]
    }
    mock_response.raise_for_status.return_value = None
    
    with patch.object(fetcher, '_make_request', return_value=mock_response):
        topics = fetcher.fetch_toutiao_hot(limit=2)
        
        assert len(topics) == 2
        assert topics[0].title == "头条话题1"
        assert topics[0].platform == "toutiao"
        assert topics[0].heat == 5000000
        assert topics[0].heat_ratio == 100.0
        assert topics[0].rank == 1

def test_baidu_fetch():
    """Test Baidu hot topic fetching with mock data"""
    fetcher = HotTopicFetcher()
    
    # Mock HTML response
    mock_html = '''
    <div class="content">
        <div data-field='{"word":"百度话题1","hot":10000000}'></div>
        <div data-field='{"word":"百度话题2","hot":9000000}'></div>
        <div data-field='{"word":"百度话题3","hot":8000000}'></div>
        <div data-field='{"word":"转义\\话题","hot":7000000}'></div>
    </div>
    '''
    
    mock_response = Mock()
    mock_response.text = mock_html
    mock_response.raise_for_status.return_value = None
    
    with patch.object(fetcher, '_make_request', return_value=mock_response):
        topics = fetcher.fetch_baidu_hot(limit=3)
        
        assert len(topics) == 3
        assert topics[0].title == "百度话题1"
        assert topics[0].platform == "baidu"
        assert topics[0].heat == 10000000
        assert topics[0].heat_ratio == 100.0
        assert topics[0].rank == 1
        
        # Test escaped characters are handled correctly
        assert topics[2].title == "转义话题"

def test_aggregation_logic():
    """Test cross-platform topic aggregation"""
    fetcher = HotTopicFetcher()
    
    # Create test topics from different platforms with duplicates
    weibo_topics = [
        HotTopic("相同话题", "weibo", 1, 1000000, 100.0, "科技", "rising", 0, "", "weibo", datetime.now().isoformat()),
        HotTopic("微博独有话题", "weibo", 2, 900000, 90.0, "娱乐", "stable", 0, "", "weibo", datetime.now().isoformat()),
    ]
    
    toutiao_topics = [
        HotTopic("相同话题", "toutiao", 1, 500000, 50.0, "科技", "rising", 0, "", "toutiao", datetime.now().isoformat()),
        HotTopic("头条独有话题", "toutiao", 2, 400000, 40.0, "商业", "stable", 0, "", "toutiao", datetime.now().isoformat()),
    ]
    
    baidu_topics = [
        HotTopic("相同话题", "baidu", 1, 700000, 70.0, "科技", "rising", 0, "", "baidu", datetime.now().isoformat()),
        HotTopic("百度独有话题", "baidu", 2, 600000, 60.0, "社会", "stable", 0, "", "baidu", datetime.now().isoformat()),
    ]
    
    result = fetcher.aggregate_topics(weibo_topics, toutiao_topics, baidu_topics)
    
    # Check aggregation stats
    assert result.platform_counts['weibo'] == 2
    assert result.platform_counts['toutiao'] == 2
    assert result.platform_counts['baidu'] == 2
    assert result.platform_counts['unique'] == 4  # 3 same + 3 unique = 6? Wait no: same + weibo + toutiao + baidu = 4 unique
    
    # Check aggregated topics
    assert len(result.top_topics) == 4
    assert result.top_topics[0].title == "相同话题"
    assert result.top_topics[0].platform == "weibo,toutiao,baidu"
    assert result.top_topics[0].heat == 1000000 + 500000 + 700000
    assert result.top_topics[0].category == "科技"

def test_retry_logic():
    """Test request retry logic for rate limiting and network errors"""
    fetcher = HotTopicFetcher(rate_limit_delay=0, max_retries=3)
    
    # Create a mock that fails twice then succeeds
    mock_response = Mock()
    mock_response.json.return_value = {"data": {"realtime": []}}
    mock_response.raise_for_status.return_value = None
    
    with patch('scripts.hot_topic_tracker.requests.Session.request') as mock_req:
        # First two calls raise exception, third succeeds
        mock_req.side_effect = [
            requests.exceptions.RequestException("Timeout"),
            requests.exceptions.RequestException("Timeout"),
            mock_response
        ]
        
        result = fetcher._make_request("https://test.com")
        
        assert result is not None
        assert mock_req.call_count == 3  # Should have retried 2 times

def test_empty_data_handling():
    """Test handling of empty or invalid API responses"""
    fetcher = HotTopicFetcher()
    
    # Test empty response
    mock_response = Mock()
    mock_response.json.return_value = {"data": {"realtime": []}}
    mock_response.raise_for_status.return_value = None
    
    with patch.object(fetcher, '_make_request', return_value=mock_response):
        topics = fetcher.fetch_weibo_hot()
        assert len(topics) == 0  # Should return empty list gracefully
    
    # Test invalid JSON
    mock_response2 = Mock()
    mock_response2.json.side_effect = json.JSONDecodeError("Invalid JSON", "", 0)
    
    with patch.object(fetcher, '_make_request', return_value=mock_response2):
        topics = fetcher.fetch_weibo_hot()
        assert len(topics) == 0  # Should handle JSON errors gracefully

def test_encode_compatibility():
    """Test character encoding and UTF-8 handling"""
    fetcher = HotTopicFetcher()
    
    # Test various character types
    test_titles = [
        "普通中文话题",
        "English Title",
        "混合中英文话题 with English",
        "特殊字符：!@#$%^&*()_+",
        "Emoji测试 🔥😀💯",
        "全角字符：＃＠＆",
    ]
    
    for title in test_titles:
        category = fetcher._detect_category(title)
        assert isinstance(category, str)
        assert len(category) > 0  # Should not fail on any title

if __name__ == "__main__":
    # Run all tests
    test_functions = [
        test_category_detection,
        test_trend_detection,
        test_weibo_fetch,
        test_toutiao_fetch,
        test_baidu_fetch,
        test_aggregation_logic,
        test_retry_logic,
        test_empty_data_handling,
        test_encode_compatibility
    ]
    
    failed = 0
    passed = 0
    
    for test_func in test_functions:
        try:
            test_func()
            print(f"✅ {test_func.__name__} passed")
            passed += 1
        except Exception as e:
            print(f"❌ {test_func.__name__} failed: {str(e)}")
            failed += 1
    
    print(f"\nTest summary: {passed} passed, {failed} failed")
    sys.exit(failed > 0)