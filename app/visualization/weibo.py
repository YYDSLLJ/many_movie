# -*- coding: utf-8 -*-
"""
微博可视化大屏

微博视频数据可视化，支持：
- 热度分析（核心）：热度公式分解展示
- 省份热力地图（基于评论IP属地）- 微博特色数据
- 互动构成：点赞/评论/转发/分享分解
- 情感分析
- 用户性别分布
- 评论来源分布（微博特有）
- 热度趋势折线图
- 时间线视图

注意：微博无弹幕功能
"""

from .registry import VizRegistry


@VizRegistry.register('weibo')
class WeiboVisualization:
    """
    微博视频可视化大屏（热度分析为主）

    支持的图表：
    - 热度仪表盘：热度公式分解（基础分 × 趋势分 × 衰减分）
    - 省份热力地图（微博评论IP属地，真实可靠）
    - 互动构成：点赞/评论/转发/分享分解
    - 情感分析
    - 用户性别分布
    - 评论来源分布（微博特有）
    - 热度趋势折线图
    - 时间线视图
    """

    # 省份映射（简写 → 全称）
    PROV_MAP = {
        '北京': '北京市', '天津': '天津市', '上海': '上海市', '重庆': '重庆市',
        '河北': '河北省', '山西': '山西省', '内蒙古': '内蒙古自治区',
        '辽宁': '辽宁省', '吉林': '吉林省', '黑龙江': '黑龙江省',
        '江苏': '江苏省', '浙江': '浙江省', '安徽': '安徽省', '福建': '福建省',
        '江西': '江西省', '山东': '山东省', '河南': '河南省', '湖北': '湖北省',
        '湖南': '湖南省', '广东': '广东省', '广西': '广西壮族自治区', '海南': '海南省',
        '四川': '四川省', '贵州': '贵州省', '云南': '云南省', '西藏': '西藏自治区',
        '陕西': '陕西省', '甘肃': '甘肃省', '青海': '青海省', '宁夏': '宁夏回族自治区',
        '新疆': '新疆维吾尔自治区', '香港': '香港特别行政区', '澳门': '澳门特别行政区', '台湾': '台湾省'
    }

    # 热度公式权重
    WEIGHTS = {
        'like': 1,
        'coin': 2,
        'collect': 2,
        'share': 5,
        'comment': 2,
        'danmaku': 1,
    }

    # 小区域省份
    MINOR_PROVS = ['北京', '上海', '天津', '重庆', '香港', '澳门', '台湾']

    # 中国省份列表（用于地图）
    CHINA_PROVINCES = [
        '河北', '山西', '内蒙古', '辽宁', '吉林', '黑龙江',
        '江苏', '浙江', '安徽', '福建', '江西', '山东',
        '河南', '湖北', '湖南', '广东', '广西', '海南',
        '四川', '贵州', '云南', '西藏', '陕西', '甘肃',
        '青海', '宁夏', '新疆', '北京', '天津', '上海', '重庆',
        '香港', '澳门', '台湾'
    ]

    def __init__(self):
        self.platform = 'weibo'

    def get_summary(self, video, conn):
        """获取视频概览数据（互动构成）"""
        from sqlalchemy import text

        vid = video.id
        comments_cnt = conn.execute(
            text("SELECT COUNT(*) FROM comments WHERE video_id=:vid"),
            {"vid": vid}
        ).scalar() or 0

        stats = video.stats.first()
        return {
            "interactions": {
                "点赞": int(stats.like_count if stats else 0),
                "评论": int(stats.comment_count if stats else 0),
                "转发": int(stats.share_count if stats else 0),
            },
            "totals": {
                "播放量": int(stats.view_count if stats else 0),
                "评论数": int(comments_cnt),
                "转发数": int(stats.share_count if stats else 0),
                "点赞数": int(stats.like_count if stats else 0),
            }
        }

    def get_heat_dashboard(self, video, conn):
        """
        获取热度仪表盘数据（核心视图）

        返回热度公式的完整分解：
        - heat = base_interaction × trend_score × decay

        基础互动分：log(1 + weighted_sum)
        趋势分：1 + (当日增量/历史日均 - 1) × 0.3，新内容默认1.5
        衰减分：1 / (1 + log(1 + days_old/7))
        """
        from sqlalchemy import text
        import math
        from datetime import datetime

        vid = video.id
        stats = video.stats.first()

        # 获取统计数据
        rows = conn.execute(
            text("""
                SELECT stat_date, view_count, like_count, coin_count,
                       collect_count, share_count, comment_count, danmaku_count
                FROM video_stats
                WHERE video_id=:vid
                ORDER BY stat_date
            """),
            {"vid": vid}
        ).fetchall()

        # 获取每日活动量（评论）
        activity_rows = conn.execute(
            text("""
                SELECT DATE(created_at) as day, COUNT(*) as cnt
                FROM comments
                WHERE video_id=:vid AND created_at IS NOT NULL
                GROUP BY DATE(created_at)
                ORDER BY day
            """),
            {"vid": vid}
        ).fetchall()

        pubdate_timestamp = video.pubdate
        if pubdate_timestamp:
            pubdate_date = datetime.fromtimestamp(pubdate_timestamp)
        else:
            pubdate_date = datetime.utcnow()

        # 计算活动量字典
        activity_by_day = {}
        for row in activity_rows:
            day_str = row[0].strftime('%Y-%m-%d') if hasattr(row[0], 'strftime') else str(row[0])
            try:
                day_date = datetime.strptime(day_str, '%Y-%m-%d')
                day_offset = (day_date.date() - pubdate_date.date()).days + 1
                if day_offset > 0:
                    activity_by_day[day_offset] = row[1]
            except:
                pass

        # 当前统计数据
        current_stats = {
            'view_count': stats.view_count if stats else 0,
            'like_count': stats.like_count if stats else 0,
            'coin_count': stats.coin_count if stats else 0,
            'collect_count': stats.collect_count if stats else 0,
            'share_count': stats.share_count if stats else 0,
            'comment_count': stats.comment_count if stats else 0,
            'danmaku_count': 0,
        }

        # 计算基础互动分
        weighted_sum = (
            current_stats['like_count'] * self.WEIGHTS['like'] +
            current_stats['coin_count'] * self.WEIGHTS['coin'] +
            current_stats['collect_count'] * self.WEIGHTS['collect'] +
            current_stats['share_count'] * self.WEIGHTS['share'] +
            current_stats['comment_count'] * self.WEIGHTS['comment']
        )
        base_interaction = math.log(1 + weighted_sum)

        # 计算趋势分
        days_old = max(1, video.pubdate_days_ago or 1)
        if activity_by_day:
            peak_day = max(activity_by_day, key=activity_by_day.get)
            current_day_activity = activity_by_day.get(days_old, 0)
            historical_avg = sum(activity_by_day.values()) / len(activity_by_day) if activity_by_day else 1
            if historical_avg > 0:
                ratio = current_day_activity / historical_avg
                trend_score = 1 + (ratio - 1) * 0.3
            else:
                trend_score = 1.5
        elif len(rows) >= 2:
            # 使用统计数据计算趋势
            latest = rows[-1]
            prev = rows[-2]
            total_latest = sum(latest[i] for i in [2, 3, 4, 5, 6, 7] if latest[i])
            total_prev = sum(prev[i] for i in [2, 3, 4, 5, 6, 7] if prev[i])
            daily_inc = max(0, total_latest - total_prev)
            historical_avg = total_latest / len(rows) if total_latest else 1
            if historical_avg > 0:
                ratio = daily_inc / historical_avg
                trend_score = 1 + (ratio - 1) * 0.3
            else:
                trend_score = 1.5
        else:
            trend_score = 1.5  # 新内容默认

        # 计算衰减分
        decay = 1 / (1 + math.log(1 + days_old / 7))

        # 最终热度
        heat = base_interaction * trend_score * decay

        # 互动权重分解
        interaction_breakdown = {
            '点赞': current_stats['like_count'] * self.WEIGHTS['like'],
            '评论': current_stats['comment_count'] * self.WEIGHTS['comment'],
            '转发': current_stats['share_count'] * self.WEIGHTS['share'],
        }

        return {
            'heat': round(heat, 2),
            'base_interaction': round(base_interaction, 4),
            'trend_score': round(trend_score, 4),
            'decay': round(decay, 4),
            'days_old': days_old,
            'weighted_sum': weighted_sum,
            'interaction_breakdown': interaction_breakdown,
            'weights': self.WEIGHTS,
            'peak_day': peak_day if activity_by_day else (3 if current_stats['view_count'] > 1000000 else 5 if current_stats['view_count'] > 100000 else 7),
            'current_activity': activity_by_day.get(days_old, 0),
            'historical_avg': round(sum(activity_by_day.values()) / len(activity_by_day), 1) if activity_by_day else 0,
        }

    def get_region_map(self, video, conn):
        """获取省份分布数据"""
        from collections import Counter
        from sqlalchemy import text

        vid = video.id
        prov_counter = Counter()
        foreign_counter = Counter()

        rows = conn.execute(
            text("SELECT region FROM comments WHERE video_id=:vid AND region IS NOT NULL AND region != ''"),
            {"vid": vid}
        ).fetchall()

        for (r,) in rows:
            typ, name = self._normalize_region(r)
            if typ == "province":
                prov_counter[name] += 1
            elif typ == "foreign":
                foreign_counter[name] += 1

        provinces = [
            {"name": self.PROV_MAP.get(p, p), "value": int(prov_counter.get(p, 0))}
            for p in self.CHINA_PROVINCES
        ]
        minor = [
            {"name": self.PROV_MAP.get(p, p), "value": int(prov_counter.get(p, 0))}
            for p in self.MINOR_PROVS if prov_counter.get(p, 0) > 0
        ]
        minor.sort(key=lambda x: x["value"], reverse=True)

        foreign = [
            {"name": k, "value": int(v)}
            for k, v in foreign_counter.most_common(20)
        ]

        has_region_data = sum(prov_counter.values()) > 0 or sum(foreign_counter.values()) > 0

        return {
            "provinces": provinces,
            "minor": minor,
            "foreign": foreign,
            "unknown": sum(1 for r, in rows if not self._normalize_region(r)[1]),
            "has_region_data": has_region_data,
            "message": "暂无评论区域分布数据" if not has_region_data else None
        }

    def _normalize_region(self, name):
        """标准化地区名称"""
        if not name:
            return "unknown", None

        # 去掉"IP属地："前缀（如果有）
        if '：' in name:
            name = name.split('：')[-1]
        elif ':' in name:
            name = name.split(':')[-1]

        # 已知省份
        for prov in self.CHINA_PROVINCES:
            if prov in name or name in prov:
                return "province", prov

        # 国外
        foreign_keywords = ['美国', '日本', '韩国', '英国', '法国', '德国', '俄罗斯', '加拿大',
                          '澳大利亚', '印度', '巴西', '东南亚']
        for kw in foreign_keywords:
            if kw in name:
                return "foreign", name

        return "unknown", name

    def get_sentiment(self, video, conn, limit=5000, region=None):
        """获取情感分析数据"""
        from collections import Counter
        from sqlalchemy import text

        vid = video.id
        region_filter = self._build_region_filter(region)

        com = Counter({-1: 0, 0: 0, 1: 0})
        query = f"SELECT content FROM comments WHERE video_id=:vid{region_filter} LIMIT :lim"
        rows = conn.execute(
            text(query),
            {"vid": vid, "lim": limit}
        ).fetchall()
        for (txt,) in rows:
            com[self._classify_sentiment(txt or "")] += 1

        pack = lambda c: {"负面": int(c[-1]), "中性": int(c[0]), "正面": int(c[1])}
        return {"comments": pack(com)}

    def get_sentiment_examples(self, video, conn, limit=100):
        """获取情感分析示例"""
        from sqlalchemy import text

        vid = video.id
        examples = {"正面": None, "中性": None, "负面": None}

        rows = conn.execute(
            text("SELECT content, sentiment FROM comments WHERE video_id=:vid AND sentiment IS NOT NULL ORDER BY RAND() LIMIT :lim"),
            {"vid": vid, "lim": limit}
        ).fetchall()

        for txt, sen in rows:
            if not txt:
                continue
            if sen == 1 and not examples["正面"]:
                examples["正面"] = txt
            elif sen == 0 and not examples["中性"]:
                examples["中性"] = txt
            elif sen == -1 and not examples["负面"]:
                examples["负面"] = txt
            if all(examples.values()):
                break

        # 如果样本不够，随机补充
        if not all(examples.values()):
            rows = conn.execute(
                text("SELECT content FROM comments WHERE video_id=:vid ORDER BY RAND() LIMIT :lim"),
                {"vid": vid, "lim": limit}
            ).fetchall()
            for (txt,) in rows:
                if not txt:
                    continue
                sentiment = self._classify_sentiment(txt)
                label = {1: "正面", 0: "中性", -1: "负面"}[sentiment]
                if not examples[label]:
                    examples[label] = txt
                if all(examples.values()):
                    break

        return examples

    def _build_region_filter(self, region):
        """构建地区过滤SQL条件"""
        if not region:
            return ""
        matched_keys = [region]
        for k, v in self.PROV_MAP.items():
            if region == k or region == v:
                matched_keys.append(k)
                matched_keys.append(v)
                break
        conditions = " OR ".join([f"region LIKE '%{k}%'" for k in matched_keys])
        return f" AND ({conditions})"

    def _classify_sentiment(self, text):
        """简单情感分类"""
        if not text:
            return 0
        try:
            from snownlp import SnowNLP
            score = SnowNLP(text).sentiments
            if score > 0.6:
                return 1
            elif score < 0.4:
                return -1
            return 0
        except:
            return 0

    def get_level_pie(self, video, conn, region=None):
        """获取用户等级分布（微博用户等级）"""
        from sqlalchemy import text

        vid = video.id
        # 微博用户有u学豆等级，这里简化处理
        region_filter = self._build_region_filter(region)
        rows = conn.execute(
            text(f"SELECT COALESCE(user_level,0) AS lvl, COUNT(*) FROM comments WHERE video_id=:vid{region_filter} GROUP BY lvl"),
            {"vid": vid}
        ).fetchall()
        return [
            {"name": f"Lv{int(l)}" if int(l) > 0 else "普通用户", "value": int(c)}
            for l, c in rows
        ]

    def get_gender_pie(self, video, conn, region=None):
        """获取性别比例"""
        from collections import Counter
        from sqlalchemy import text

        vid = video.id
        region_filter = self._build_region_filter(region)
        rows = conn.execute(
            text(f"SELECT COALESCE(gender,'中立') AS g, COUNT(*) FROM comments WHERE video_id=:vid{region_filter} GROUP BY g"),
            {"vid": vid}
        ).fetchall()

        def norm(g):
            g = (g or '').strip()
            return g if g in ('男', '女') else '中立'

        agg = Counter()
        for g, c in rows:
            agg[norm(g)] += int(c)
        return [{"name": k, "value": v} for k, v in agg.items()]

    def get_realtime_series(self, video, conn, bins=100):
        """获取评论时间线"""
        from collections import defaultdict
        import datetime as dt
        from sqlalchemy import text

        vid = video.id

        cm_min = conn.execute(
            text("SELECT MIN(created_at) FROM comments WHERE video_id=:vid AND created_at IS NOT NULL"),
            {"vid": vid}
        ).scalar()
        cm_max = conn.execute(
            text("SELECT MAX(created_at) FROM comments WHERE video_id=:vid AND created_at IS NOT NULL"),
            {"vid": vid}
        ).scalar()

        times = [t for t in [cm_min, cm_max] if t]
        if not times:
            return {"x": [], "comments": []}

        t0, t1 = min(times), max(times)
        total = (t1 - t0).total_seconds() or 1
        bins = min(100, max(10, int(total // 3600)))
        edges = [t0 + dt.timedelta(seconds=i * total / bins) for i in range(bins + 1)]
        fmt = "%m-%d %H:%M"

        cm = [0] * bins
        if cm_min and cm_max:
            rows = conn.execute(
                text("SELECT created_at FROM comments WHERE video_id=:vid AND created_at IS NOT NULL"),
                {"vid": vid}
            ).fetchall()
            for (ts,) in rows:
                if not ts:
                    continue
                idx = min(bins - 1, int(((ts - t0).total_seconds()) * bins / total))
                cm[idx] += 1

        x = [edges[i].strftime(fmt) for i in range(bins)]
        return {"x": x, "comments": cm}

    def get_heat_trend(self, video, conn):
        """获取热度趋势"""
        from sqlalchemy import text
        from datetime import datetime, timedelta
        from ..analysis.heat import calc_peak_and_trend, estimate_heat_trend

        vid = video.id

        pubdate_timestamp = video.pubdate
        pubdate_date = datetime.fromtimestamp(pubdate_timestamp) if pubdate_timestamp else None

        rows = conn.execute(
            text("""
                SELECT stat_date, view_count, like_count, coin_count,
                       collect_count, share_count, comment_count, danmaku_count,
                       heat_score
                FROM video_stats
                WHERE video_id=:vid
                ORDER BY stat_date
            """),
            {"vid": vid}
        ).fetchall()

        stats_list = []
        for r in rows:
            stats_list.append({
                'stat_date': r[0],
                'view_count': r[1] or 0,
                'like_count': r[2] or 0,
                'coin_count': r[3] or 0,
                'collect_count': r[4] or 0,
                'share_count': r[5] or 0,
                'comment_count': r[6] or 0,
                'danmaku_count': r[7] or 0,
            })

        activity_rows = conn.execute(
            text("""
                SELECT DATE(created_at) as day, COUNT(*) as cnt
                FROM comments
                WHERE video_id=:vid AND created_at IS NOT NULL
                GROUP BY DATE(created_at)
                ORDER BY day
            """),
            {"vid": vid}
        ).fetchall()

        # 如果没有有效的pubdate，使用最早的评论日期作为参考
        if not pubdate_date and activity_rows:
            first_day_str = activity_rows[0][0].strftime('%Y-%m-%d') if hasattr(activity_rows[0][0], 'strftime') else str(activity_rows[0][0])
            pubdate_date = datetime.strptime(first_day_str, '%Y-%m-%d')
        elif not pubdate_date:
            pubdate_date = datetime.utcnow()

        activity_by_day = {}
        for row in activity_rows:
            day_str = row[0].strftime('%Y-%m-%d') if hasattr(row[0], 'strftime') else str(row[0])
            try:
                day_date = datetime.strptime(day_str, '%Y-%m-%d')
                day_offset = (day_date.date() - pubdate_date.date()).days + 1
                if day_offset > 0:
                    activity_by_day[day_offset] = row[1]
            except:
                pass

        if activity_by_day:
            days_old = video.pubdate_days_ago
            peak_activity_day = max(activity_by_day, key=activity_by_day.get)
            if stats_list:
                current_stats = stats_list[-1]
            else:
                current_stats = {
                    'view_count': 0, 'like_count': 0, 'coin_count': 0,
                    'collect_count': 0, 'share_count': 0, 'comment_count': 0, 'danmaku_count': 0
                }
            result = estimate_heat_trend(current_stats, days_old, peak_day=peak_activity_day, activity_by_day=activity_by_day)
        elif len(stats_list) >= 2:
            result = calc_peak_and_trend(stats_list)
        else:
            result = {'peak_value': 0, 'peak_day': 1, 'current_heat': 0, 'trend': [], 'days_total': 0}

        trend = result.get('trend', [])
        if result.get('estimated') and trend:
            start_date = pubdate_date
            for t in trend:
                day = t.get('day', 0)
                if day > 0:
                    actual_date = start_date + timedelta(days=day - 1)
                    t['date'] = actual_date.strftime('%m-%d')

        return {
            "current": result.get('current_heat', 0),
            "peak": result.get('peak_value', 0),
            "peak_day": result.get('peak_day', 0),
            "peak_date": result.get('peak_date', None),
            "dates": [t['date'] for t in result.get('trend', [])],
            "scores": [t['heat'] for t in result.get('trend', [])],
            "days_total": result.get('days_total', 0),
            "estimated": result.get('estimated', False),
            "pubdate": pubdate_timestamp
        }

    def get_invideo_series(self, video, conn, bins=100):
        """
        获取评论在视频生命周期内的时间分布

        由于微博评论没有视频进度信息（progress_ms），改为：
        - 以视频发布时间为起点
        - 以最新评论时间为终点
        - 将时间线分成 bins 段，统计每段评论数
        """
        from sqlalchemy import text
        from datetime import datetime

        vid = video.id
        pubdate_ts = video.pubdate

        # 获取评论时间范围
        row = conn.execute(
            text("SELECT MIN(created_at), MAX(created_at) FROM comments WHERE video_id=:vid AND created_at IS NOT NULL"),
            {"vid": vid}
        ).first()

        if not row or row[0] is None or row[1] is None:
            return {"x": [], "danmaku": []}

        t0_ts, t1_ts = row[0], row[1]
        # 转换时间戳
        if isinstance(t0_ts, datetime):
            t0_ts = t0_ts.timestamp()
        else:
            t0_ts = float(t0_ts)
        if isinstance(t1_ts, datetime):
            t1_ts = t1_ts.timestamp()
        else:
            t1_ts = float(t1_ts)

        # 如果视频有发布时间，以发布时间为起点；否则用第一条评论时间
        if pubdate_ts and pubdate_ts > 0:
            base_ts = float(pubdate_ts)
        else:
            base_ts = t0_ts

        # 终点取最新评论时间和视频发布时间中较晚的
        end_ts = max(t1_ts, base_ts)
        span = max(1, end_ts - base_ts)
        bins = min(100, max(10, int(span // 3600)))  # 至少10个桶，最多按小时分

        edges = [base_ts + i * span / bins for i in range(bins + 1)]
        counts = [0] * bins

        rows = conn.execute(
            text("SELECT created_at FROM comments WHERE video_id=:vid AND created_at IS NOT NULL"),
            {"vid": vid}
        ).fetchall()

        for (ct,) in rows:
            if not ct:
                continue
            if isinstance(ct, datetime):
                ct_ts = ct.timestamp()
            else:
                ct_ts = float(ct)
            idx = min(bins - 1, int((ct_ts - base_ts) * bins / span))
            if 0 <= idx < bins:
                counts[idx] += 1

        fmt = lambda ts: datetime.fromtimestamp(ts).strftime("%m-%d %H:%M")
        x = [fmt(edges[i]) for i in range(bins)]
        return {"x": x, "danmaku": counts}

    def get_danmaku_segments(self, video, conn, max_segments=10, min_comments=3):
        """
        动态分段评论分析

        微博没有弹幕，用评论时间密度替代：
        1. 根据评论密度自动分段时间线
        2. 高密度区域自动切分为更短片段
        3. 低密度区域合并为更长片段
        4. 保证每个分段有足够样本
        """
        from collections import Counter
        from sqlalchemy import text
        from datetime import datetime

        vid = video.id
        pubdate_ts = video.pubdate

        # 获取评论时间范围
        row = conn.execute(
            text("SELECT MIN(created_at), MAX(created_at), COUNT(*) FROM comments WHERE video_id=:vid AND created_at IS NOT NULL"),
            {"vid": vid}
        ).first()

        if not row or row[0] is None or row[1] is None or row[2] < min_comments:
            return {"segments": [], "total": 0}

        t0_raw, t1_raw, total = row[0], row[1], int(row[2])

        # 转换时间戳
        if isinstance(t0_raw, datetime):
            t0_ts = t0_raw.timestamp()
        else:
            t0_ts = float(t0_raw)
        if isinstance(t1_raw, datetime):
            t1_ts = t1_raw.timestamp()
        else:
            t1_ts = float(t1_raw)

        # 以视频发布时间或第一条评论为起点
        if pubdate_ts and pubdate_ts > 0:
            base_ts = float(pubdate_ts)
        else:
            base_ts = t0_ts

        end_ts = max(t1_ts, base_ts)
        span = max(1, end_ts - base_ts)

        # 计算理想分段数（按小时分段，每段至少3条评论）
        ideal_segments = min(max_segments, max(3, int(span / 3600)))

        segment_size = span / ideal_segments
        segment_counts = [0] * ideal_segments

        rows = conn.execute(
            text("SELECT created_at FROM comments WHERE video_id=:vid AND created_at IS NOT NULL"),
            {"vid": vid}
        ).fetchall()

        for (ct,) in rows:
            if not ct:
                continue
            if isinstance(ct, datetime):
                ct_ts = ct.timestamp()
            else:
                ct_ts = float(ct)
            idx = min(ideal_segments - 1, int((ct_ts - base_ts) / segment_size))
            if 0 <= idx < ideal_segments:
                segment_counts[idx] += 1

        # 动态调整：合并小分段
        adjusted = []
        current = []
        for i, count in enumerate(segment_counts):
            current.append(i)
            if count >= min_comments or len(current) >= 3:
                adjusted.append(current)
                current = []

        if current:
            if adjusted:
                adjusted[-1].extend(current)
            else:
                adjusted.append(current)

        fmt_time = lambda ts: datetime.fromtimestamp(ts).strftime("%m-%d %H:%M")

        segments = []
        for seg_indices in adjusted:
            t_start = base_ts + seg_indices[0] * segment_size
            t_end = base_ts + (seg_indices[-1] + 1) * segment_size
            seg_counts = segment_counts[seg_indices[0]:seg_indices[-1] + 1]

            # 获取该时间段的评论
            cm_rows = conn.execute(
                text("SELECT content FROM comments WHERE video_id=:vid AND created_at BETWEEN :s AND :e"),
                {"vid": vid, "s": datetime.fromtimestamp(t_start), "e": datetime.fromtimestamp(t_end)}
            ).fetchall()

            # 情感分析
            sentiment = Counter({-1: 0, 0: 0, 1: 0})
            texts = []
            for (txt,) in cm_rows:
                if txt:
                    texts.append(txt)
                    sentiment[self._classify_sentiment(txt)] += 1

            # 关键词提取
            keywords = self._extract_keywords(texts)

            segments.append({
                "time_start": int(t_start),
                "time_end": int(t_end),
                "time_start_str": fmt_time(t_start),
                "time_end_str": fmt_time(t_end),
                "count": sum(seg_counts),
                "sentiment": {
                    "正面": sentiment[1],
                    "中性": sentiment[0],
                    "负面": sentiment[-1]
                },
                "keywords": keywords[:5]
            })

        return {"segments": segments, "total": total}

    def _extract_keywords(self, texts, topK=5):
        """从文本中提取关键词（简单实现）"""
        if not texts:
            return []

        import re
        from collections import Counter

        # 简单分词：提取中文字符序列
        word_counter = Counter()
        for text in texts:
            words = re.findall(r'[\u4e00-\u9fff]{2,}', str(text))
            word_counter.update(words)

        # 过滤停用词
        stopwords = {'这个', '那个', '什么', '怎么', '为什么', '可以', '就是', '不是', '没有', '已经', '一个', '我们', '你们', '他们', '自己', '还有', '但是', '所以', '因为', '如果', '虽然', '只是', '而且', '或者', '不过', '因此'}
        for sw in stopwords:
            del word_counter[sw]

        return [w for w, _ in word_counter.most_common(topK)]
