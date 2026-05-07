# -*- coding: utf-8 -*-
"""
微博爬虫

微博视频数据爬取，支持：
- 视频基本信息（标题、作者、封面）
- 统计数据（播放、点赞、评论、转发）
- 评论列表（含IP属地）
- 无弹幕功能

参考微博移动端API: https://m.weibo.cn
"""

import re
import time
import requests
from . import BaseSpider, SpiderRegistry


class WeiboSpider(BaseSpider):
    """微博视频爬虫"""

    URL_PATTERNS = [
        r'weibo\.com/tv/show/([\w:]+)',      # 微博电视链接
        r'weibo\.com/show/([\w:]+)',          # 微博show链接
        r'm\.weibo\.cn/v/([\w:]+)',          # 移动端链接
        r'weibo\.com/detail/([\w:]+)',       # 详情页链接
    ]

    BASE_URL = 'https://m.weibo.cn'
    COMMENT_API_URL = 'https://weibo.com/ajax/statuses/buildComments'
    VIDEO_INFO_API_URL = 'https://weibo.com/ajax/statuses/show'

    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://weibo.com/',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'X-Requested-With': 'XMLHttpRequest',
    }

    def __init__(self, cookie='', proxy=None, use_proxy=True):
        self.cookie = cookie
        self.proxy = proxy
        self.use_proxy = use_proxy
        self._session = None

    def _get_session(self):
        """获取请求会话"""
        if self._session is None:
            self._session = requests.Session()
            self._session.headers.update(self.HEADERS)
            if self.cookie:
                self._session.headers['Cookie'] = self.cookie
        return self._session

    def _get_proxies(self):
        """获取代理配置"""
        if self.use_proxy and self.proxy:
            return {
                'http': self.proxy,
                'https': self.proxy,
            }
        return None

    def _requests_with_fallback(self, url, method='get', **kwargs):
        """发送请求，代理失败时回退到直接连接"""
        proxies = kwargs.pop('proxies', None)

        if proxies:
            try:
                if method == 'get':
                    resp = requests.get(url, **kwargs)
                else:
                    resp = requests.post(url, **kwargs)
                return resp
            except (requests.exceptions.ProxyError, requests.exceptions.ConnectionError) as e:
                print(f"代理失败，回退到直接连接: {e}")
                if method == 'get':
                    return requests.get(url, **kwargs)
                else:
                    return requests.post(url, **kwargs)
        else:
            if method == 'get':
                return requests.get(url, **kwargs)
            else:
                return requests.post(url, **kwargs)

    @classmethod
    def extract_id(cls, url):
        """从URL提取微博视频ID

        优先返回mid参数（如果存在），否则返回URL中的视频ID
        """
        # 优先从query参数获取mid
        mid_match = re.search(r'[?&]mid=([\w:]+)', url)
        if mid_match:
            return mid_match.group(1)

        # 从URL路径中提取
        for pattern in cls.URL_PATTERNS:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

    def get_video_info(self, weibo_id, retries=3):
        """获取视频基本信息

        Args:
            weibo_id: 微博视频的mid (不是object_id)
        """
        url = self.VIDEO_INFO_API_URL
        params = {'id': weibo_id}

        for attempt in range(retries):
            try:
                session = self._get_session()
                resp = session.get(
                    url,
                    params=params,
                    proxies=self._get_proxies(),
                    timeout=15
                )
                if resp.status_code != 200:
                    if attempt < retries - 1:
                        time.sleep(1)
                        continue
                    raise Exception(f"微博API返回状态码: {resp.status_code}")

                data = resp.json()
                if data.get('ok') != 1:
                    msg = data.get('message') or data.get('msg') or '请检查Cookie是否有效'
                    raise Exception(f"微博API返回错误: {msg}")
                break
            except (requests.exceptions.ProxyError, requests.exceptions.ConnectionError) as e:
                if attempt < retries - 1:
                    time.sleep(1)
                    continue
                raise Exception(f"网络错误: {e}")

        # 解析微博视频详情
        user = data.get('user', {})
        page_info = data.get('page_info', {})
        media_info = page_info.get('media_info', {})

        # 获取视频时长（秒转毫秒）
        duration_sec = media_info.get('duration', 0) or 0
        duration_ms = int(duration_sec * 1000)

        # 封面图
        page_pic = page_info.get('page_pic', {})
        if isinstance(page_pic, dict):
            cover = page_pic.get('url', '')
        elif isinstance(page_pic, str):
            cover = page_pic
        else:
            cover = ''
        if not cover:
            # 备用：使用big_pic_info
            big_pic = page_info.get('big_pic_info', {})
            if isinstance(big_pic, dict):
                pic_big = big_pic.get('pic_big', {})
                if isinstance(pic_big, dict):
                    cover = pic_big.get('url', '')

        # 标题：从text中提取或使用content2
        title = data.get('text', '')[:200]
        content2 = page_info.get('content2', '')
        if content2 and len(content2) < 200:
            title = content2

        # object_id (视频真实ID，格式如 1034:5294852942790678)
        object_id = page_info.get('object_id', weibo_id)

        # 发布时间：优先使用video_publish_time，否则用created_at
        pubdate = data.get('video_publish_time', 0)
        if not pubdate:
            created_at_str = data.get('created_at', '')
            pubdate = self._parse_weibo_time(created_at_str)

        return {
            'platform': 'weibo',
            'platform_id': weibo_id,  # 使用mid作为platform_id（API需要mid）
            'title': title,
            'author': user.get('screen_name', ''),
            'author_face': user.get('profile_image_url', ''),
            'cover': cover,
            'url': f'https://weibo.com/tv/show/{object_id}?mid={weibo_id}',
            'duration_ms': duration_ms,
            'extra_data': {
                'mid': weibo_id,
                'desc': data.get('text_raw', data.get('text', '')),
                'pubdate': pubdate,
            }
        }

    def get_video_stats(self, weibo_id, retries=3):
        """获取视频统计数据

        Args:
            weibo_id: 微博视频的mid
        """
        url = self.VIDEO_INFO_API_URL
        params = {'id': weibo_id}

        for attempt in range(retries):
            try:
                session = self._get_session()
                resp = session.get(
                    url,
                    params=params,
                    proxies=self._get_proxies(),
                    timeout=15
                )
                if resp.status_code != 200:
                    if attempt < retries - 1:
                        time.sleep(1)
                        continue
                    raise Exception(f"微博API返回状态码: {resp.status_code}")

                data = resp.json()
                if data.get('ok') != 1:
                    msg = data.get('message') or data.get('msg') or '请检查Cookie是否有效'
                    raise Exception(f"微博API返回错误: {msg}")
                break
            except (requests.exceptions.ProxyError, requests.exceptions.ConnectionError) as e:
                if attempt < retries - 1:
                    time.sleep(1)
                    continue
                raise Exception(f"网络错误: {e}")

        # 解析统计数据
        page_info = data.get('page_info', {})
        # 播放量：使用online_users_number（在线观看人数，可作为播放参考）
        view_count = page_info.get('online_users_number', 0) or 0

        return {
            'view_count': view_count,
            'like_count': data.get('attitudes_count', 0) or 0,
            'coin_count': 0,  # 微博无硬币
            'collect_count': 0,  # 微博无收藏
            'comment_count': data.get('comments_count', 0) or 0,
            'share_count': data.get('reposts_count', 0) or 0,
            'danmaku_count': 0,  # 微博无弹幕
        }

    def _get_comment_session(self):
        """获取评论API的请求会话"""
        session = requests.Session()
        session.headers.update(self.HEADERS)
        if self.cookie:
            session.headers['Cookie'] = self.cookie
        return session

    def get_comments(self, weibo_id, page=1, page_size=20, retries=3):
        """获取评论列表（含IP属地）"""
        all_comments = []
        max_pages = 20  # 限制最多翻页数

        page_num = 1
        max_id = 0
        while page_num <= max_pages and len(all_comments) < page * page_size:
            # 使用 buildComments API
            url = self.COMMENT_API_URL
            params = {
                'is_reload': 1,
                'id': weibo_id,  # 使用mid作为视频ID
                'is_show_bulletin': 2,
                'is_mix': 0,
                'max_id': max_id,
                'count': page_size,
                'uid': '',
                'fetch_level': 0,
                'locale': 'zh-CN',
                'expand_text': 0,
            }

            data = None
            for attempt in range(retries):
                try:
                    session = self._get_comment_session()
                    resp = session.get(
                        url,
                        params=params,
                        proxies=self._get_proxies(),
                        timeout=15
                    )
                    if resp.status_code != 200:
                        if attempt < retries - 1:
                            time.sleep(1)
                            continue
                        break
                    data = resp.json()
                    break
                except (requests.exceptions.ProxyError, requests.exceptions.ConnectionError) as e:
                    if attempt < retries - 1:
                        time.sleep(1)
                        continue
                    return []

            if data is None or data.get('ok') != 1:
                break

            comments = data.get('data', [])
            if not comments:
                break

            for item in comments:
                created_at = item.get('created_at', '')
                text = item.get('text', '')
                user = item.get('user', {})
                # IP属地从user.location获取（实际响应中无ip_location字段）
                ip_region = user.get('location', '')

                comment = {
                    'content': text,
                    'user_name': user.get('screen_name', ''),
                    'user_level': 0,
                    'gender': '男' if user.get('gender') == 'm' else '女' if user.get('gender') == 'f' else '中立',
                    'region': ip_region,
                    'created_at': self._parse_weibo_time(created_at),
                    'like_count': item.get('like_count', 0),
                }
                all_comments.append(comment)

            # 检查是否有更多数据
            max_id = data.get('max_id', 0)
            if max_id == 0:
                break

            page_num += 1
            time.sleep(1.5)  # 延时

        # 返回指定页的数据
        start = (page - 1) * page_size
        end = start + page_size
        return all_comments[start:end]

    def _parse_weibo_time(self, time_str):
        """解析微博时间格式"""
        if not time_str:
            return 0

        try:
            from datetime import datetime
            if isinstance(time_str, int):
                return time_str
            # 微博时间格式: "Mon May 04 14:17:13 +0800 2026"
            dt = datetime.strptime(time_str, '%a %b %d %H:%M:%S %z %Y')
            return int(dt.timestamp())
        except:
            return 0

    def get_danmaku(self, weibo_id):
        """微博没有弹幕"""
        return []

    def crawl_comments_and_danmaku(self, weibo_id, max_comments=2000, max_danmaku=0):
        """
        爬取视频的全部评论和弹幕

        Args:
            weibo_id: 微博视频ID
            max_comments: 最大评论数（默认2000）
            max_danmaku: 微博无弹幕，默认0

        Returns:
            dict: {'comments': [...], 'danmaku': []}
        """
        all_comments = []
        page = 1
        page_size = 20
        consecutive_empty = 0

        while len(all_comments) < max_comments:
            comments = self.get_comments(weibo_id, page=page, page_size=page_size)
            if not comments:
                consecutive_empty += 1
                if consecutive_empty >= 3:
                    break
            else:
                consecutive_empty = 0
                all_comments.extend(comments)
            page += 1
            time.sleep(1.5)

        all_comments = all_comments[:max_comments]

        return {
            'comments': all_comments,
            'danmaku': []  # 微博无弹幕
        }


# 注册爬虫
SpiderRegistry.register('weibo', WeiboSpider)
