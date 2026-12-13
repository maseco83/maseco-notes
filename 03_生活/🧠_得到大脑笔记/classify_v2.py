#!/usr/bin/env python3
"""
智能分类整理得到大脑笔记脚本 v2
修复：正确映射 sync_index 中的 html 文件名到实际的 md 文件
"""

import os
import json
import re
from collections import defaultdict
from pathlib import Path

BASE = Path('/Users/xsx/maseco-notes/maseco-notes/03_生活/🧠_得到大脑笔记')
SYNC_INDEX = BASE / '.sync_index.json'

# ========== 分类关键词 ==========
WORK_KEYWORDS = [
    '电力', '供电', '安全', '营销', '党建', '会议', '迎检', '竞聘', '电网',
    '工作', '岗位', '分工', '主任', '书记', '汇报', '检查', '考核', '绩效',
    '安全生产', '安全管理', '事故', '隐患', '整改', '值班', '排班',
    '客服', '12398', '投诉', '服务评价', '用户签收', '月度营销',
    '党委', '纪检', '廉洁', '作风', '纪律', '支部', '党员', '党课',
    '安全大检查', '问题反馈',
    '责任伦理', '结果导向', '职场', '职场思考', '岗位调整', '工作压力',
    '马主任', '竞聘', '述职', '年终', '总结报告',
    '班组', '班组长', '运维', '检修', '抢修', '停电', '送电', '线路',
    '台区', '配电', '变压器', '电表', '采集', '用电', '负荷',
    '两票', '三制', '四不放过', '五防', '安规', '规程',
    '开会', '讨论', '工作安排', '任务分配', '项目推进',
]

LEARN_KEYWORDS = [
    'AI', '大模型', 'MarkItDown', '机器学习', '深度学习', '神经网络',
    '知识管理', '个人成长', '读书笔记', '读书', '阅读', '习惯',
    'AI部署', 'AI工具', 'AI知识库', 'AI录音', '录音卡',
    '编程', '代码', '开发', '技术', '开源', 'GitHub', 'Git',
    'LLM', 'Prompt', '提示词', 'Agent', '智能体', 'Coze', '扣子',
    '豆包', 'ChatGPT', 'Claude', 'Gemini', '通义', '文心',
    '学习', '教育', '培训', '课程', '教程', '技能', '能力',
    '方法论', '核心方法论', '学习框架', '学习计划',
    '电子书', 'Kindle', '微信读书', '得到', '罗振宇',
    '思维模型', '认知', '心智', '逻辑', '推理', '批判性思维',
    '效率', '时间管理', '生产力', '工具链', '工作流',
    '笔记自动化', '自动化', '流程梳理', '工作流优化',
    '微软', 'Office', 'Markdown', '格式转换', '格式',
    '双平台协同', '知识库最优配置',
]

INVEST_KEYWORDS = [
    '基金', 'ETF', '股票', '理财', '收益', '资产配置', '非对称收益',
    '消费决策', '消费心理', '消费现象', '消费观念',
    '投资', '投资框架', '定投', '仓位', '仓位决策',
    '收入', '利润', '赚钱', '挣钱', '差价', '转卖', '二手',
    '出租屋', '回报率', '资产', '负债', '财务自由', '被动收入',
    '税务', '税收', '发票', '抽奖', '经济',
    '百万富翁', '收购', '创业', '商业模式',
    '变现', '变现方式', '主流观点',
    '省钱', '省钱方法', '省钱攻略', '省钱技巧',
    '积分', '捐赠', '捐赠活动',
    '定价', '定价策略', '价格对比', '会员费用',
    'Pro会员', '订阅', '付费',
    '赚钱模式', '商业模式', '商业模式设计',
    '获取利润', '解决问题', '利润方式',
]

SIDEHUSTLE_KEYWORDS = [
    '副业', '自媒体', '抖音', '闲鱼', '变现', '创业', '一人公司',
    '带货', '视频剪辑', '内容创作', '知识资产', '无人直播', '短视频',
    '公众号', '小红书', '小红书笔记', 'B站', 'youtube',
    '无货源', '无货源电商', '非标品', '新渠道',
    '日记写作', '写作原则', '写作实践',
    '内容', '内容整理', '信息整理', '内容输出',
    '创业输出', '个人突破', '创业方式',
    '流量焦虑', '知识资产积累',
    '副业应用',
    '纪念日', '历史故事',
    '热情', '睡着', '注册',
    'PPT', '自动生成',
    '书籍推荐', '博主推荐',
]

LIFE_KEYWORDS = [
    '家庭', '妈妈', '爸爸', '老婆', '瑶瑶', '乐涵', '孩子',
    '健康', '就医', '医院', '看病', '体检', '中药', '西药', '用药',
    '头晕', '血压', '心脏', '冠心病', '眩晕症', '骨科', '急诊',
    '住院', '出院', '复诊', '问诊', '医生', '护士', '门诊',
    '日记', '生活', '春节', '游玩', '体验', '记录', '愿望清单',
    '聚会', '大餐', '聚餐', '吃饭', '火锅', '餐饮', '餐厅',
    '散步', '走路', '健身', '训练', '锻炼', '运动', '腿部', '脚部',
    '天气', '饮品', '广东天气', '饮料', '喝水', '饮水',
    '短袖', '趣味', '趣事', '拜年',
    '儿童公园', '公园', '游玩体验',
    '美好', '简简单单', '情绪价值', '内耗', '快乐', '自我',
    '声音', '音色', '嗓音', '录音', '语音',
    '家人', '希望', '早点回家', '时间安排',
    '未来', '最有价值', '五种人',
    '海豹突击队', '无器械', '居家健身', '全身训练',
    '功能性', '健康状态', '腿部状态', '紧绷',
    '假期', '春节假期', '九天', '活动记录',
    '最后一天', '假期最后一天',
    '初体验', '思考', '语音日记',
    '明天', '今天', '昨天', '晚上', '早上', '午后',
    'Get笔记', 'get笔记',
]


def classify_note(title, content):
    """基于标题和内容进行分类"""
    text = (title + ' ' + content).lower()
    
    scores = defaultdict(int)
    
    for kw in WORK_KEYWORDS:
        cnt = text.count(kw.lower())
        if cnt > 0:
            scores['工作'] += cnt * 2
    
    for kw in LEARN_KEYWORDS:
        cnt = text.count(kw.lower())
        if cnt > 0:
            scores['学习'] += cnt * 2
    
    for kw in INVEST_KEYWORDS:
        cnt = text.count(kw.lower())
        if cnt > 0:
            scores['投资'] += cnt * 2
    
    for kw in SIDEHUSTLE_KEYWORDS:
        cnt = text.count(kw.lower())
        if cnt > 0:
            scores['副业'] += cnt * 2
    
    for kw in LIFE_KEYWORDS:
        cnt = text.count(kw.lower())
        if cnt > 0:
            scores['生活'] += cnt * 2
    
    if not scores:
        return '其他'
    
    max_score = max(scores.values())
    top_cats = [cat for cat, sc in scores.items() if sc == max_score]
    
    priority = ['工作', '学习', '副业', '投资', '生活']
    for p in priority:
        if p in top_cats:
            return p
    
    return top_cats[0]


def get_subcategory(title, content, category):
    """根据分类确定二级子分类"""
    text = (title + ' ' + content).lower()
    
    if category == '工作':
        if any(kw in text for kw in ['安全', '隐患', '整改', '事故', '大检查', '安全管理', '安全生产']):
            return '电力安全'
        elif any(kw in text for kw in ['营销', '用户', '服务', '12398', '投诉', '月度营销', '签收']):
            return '电网营销'
        elif any(kw in text for kw in ['供电', '配电', '台区', '线路', '抢修', '检修', '运维']):
            return '供电服务'
        elif any(kw in text for kw in ['党建', '党委', '支部', '书记', '纪检', '廉洁', '党课']):
            return '党建人事'
        elif any(kw in text for kw in ['岗位', '分工', '主任', '竞聘', '述职', '绩效', '考核', '职场']):
            return '党建人事'
        else:
            return '综合工作'
    
    elif category == '学习':
        if any(kw in text for kw in ['AI', '大模型', '机器学习', '深度学习', '神经网络', 'Agent', '智能体', 'LLM', 'Coze', '扣子', '豆包', 'ChatGPT', 'Claude', '提示词', '微软', 'MarkItDown', '开源', '格式转换']):
            return 'AI与大模型'
        elif any(kw in text for kw in ['知识管理', '知识库', '工具链', '工作流', '笔记自动化', '效率', '生产力', '双平台协同']):
            return '知识管理'
        elif any(kw in text for kw in ['读书', '读书笔记', '书籍', '电子书', '阅读习惯', '作家', '作者', '罗振宇', '得到', '思维模型']):
            return '读书笔记'
        elif any(kw in text for kw in ['个人成长', '方法论', '学习框架', '认知', '心智', '逻辑', '推理', '批判性思维']):
            return '个人成长'
        else:
            return '综合学习'
    
    elif category == '投资':
        if any(kw in text for kw in ['基金', 'ETF', '定投', '医疗', '股票', '仓位']):
            return '基金ETF'
        elif any(kw in text for kw in ['消费', '消费决策', '消费心理', '消费现象', '消费观念', '省钱']):
            return '消费决策'
        elif any(kw in text for kw in ['资产', '负债', '出租屋', '回报率', '财务', '收入', '利润', '赚钱', '差价', '转卖', '二手', '投资框架', '非对称收益']):
            return '资产配置'
        else:
            return '综合投资'
    
    elif category == '副业':
        if any(kw in text for kw in ['自媒体', '抖音', '小红书', '公众号', 'B站', 'youtube', '短视频', '无人直播', '流量焦虑', '内容创作', '内容输出', '信息整理', '日记写作', '写作', '历史故事', '纪念日']):
            return '自媒体'
        elif any(kw in text for kw in ['闲鱼', '无货源', '非标品', '转卖', '二手手机', '新渠道']):
            return '闲鱼电商'
        elif any(kw in text for kw in ['视频剪辑', '内容创作', '知识资产', '创业', '一人公司', '变现', '创业输出', '个人突破', '创业方式', 'PPT', '自动生成', '书籍推荐', '博主推荐', '热情', '注册', 'AI工具在副业', '副业应用', '内容', '内容整理', '信息整理', '内容输出', '知识资产积累', '流量焦虑']):
            return '内容创作'
        else:
            return '综合副业'
    
    elif category == '生活':
        if any(kw in text for kw in ['妈妈', '爸爸', '老婆', '瑶瑶', '乐涵', '孩子', '家人', '家庭', '希望', '早点回家', '团圆', '拜年', '聚会', '大餐', '聚餐']):
            return '家庭日常'
        elif any(kw in text for kw in ['健康', '就医', '医院', '看病', '体检', '中药', '西药', '头晕', '血压', '心脏', '冠心病', '眩晕症', '骨科', '急诊', '住院', '出院', '复诊', '问诊', '医生', '护士', '门诊', '散步', '走路', '健身', '训练', '锻炼', '腿部', '脚部', '天气', '饮品', '广东天气', '饮料', '喝水', '饮水', '海豹突击队', '无器械', '居家健身', '全身训练', '功能性', '健康状态', '紧绷']):
            return '医疗健康'
        elif any(kw in text for kw in ['日记', '愿望清单', '春节', '游玩', '体验', '记录', '语音日记', '初体验', '简单', '美好', '情绪价值', '内耗', '快乐', '自我', '声音', '音色', '嗓音', '录音', '语音', '短袖', '趣味', '趣事', '儿童公园', '公园', '假期', '活动记录', '最后一天', '明天', '今天', '昨天', '晚上', '早上', '午后', 'Get笔记', 'get笔记', 'Pro会员', '会员费用', '价格对比', '录音卡']):
            return '日记记录'
        else:
            return '综合生活'
    
    return '其他'


def main():
    # 读取sync_index.json
    with open(SYNC_INDEX, 'r', encoding='utf-8') as f:
        index_data = json.load(f)
    
    notes = index_data.get('notes', [])
    print(f"Total notes in index: {len(notes)}")
    
    # 建立 html -> md 文件映射
    # sync_index 中的 note_file 是 html 文件名，实际文件是 md
    html_to_md = {}
    for note in notes:
        html_file = note.get('note_file', '')
        if html_file.endswith('.html'):
            md_file = html_file[:-5] + '.md'  # replace .html with .md
            html_to_md[html_file] = md_file
    
    # 扫描所有现有的 md 文件
    existing_md_files = set()
    md_file_map = {}  # md_filename -> full_path
    for year_dir in sorted(BASE.iterdir()):
        if year_dir.is_dir() and year_dir.name.startswith('20'):
            for f in year_dir.iterdir():
                if f.suffix == '.md':
                    existing_md_files.add(f.name)
                    md_file_map[f.name] = str(f)
    
    print(f"Existing .md files: {len(existing_md_files)}")
    
    # 匹配笔记
    unmatched_html = []
    note_contents = {}  # md_filename -> {title, content, date, note_data}
    
    for note in notes:
        html_file = note.get('note_file', '')
        md_file = html_to_md.get(html_file, html_file)
        
        if md_file in existing_md_files:
            full_path = Path(md_file_map[md_file])
            with open(full_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 取前3000字用于分类
            note_contents[md_file] = {
                'title': note.get('title', ''),
                'content': content[:3000],
                'full_content': content,
                'date': note.get('date', ''),
                'time': note.get('time', ''),
                'tags': note.get('tags', []),
                'html_file': html_file,
            }
        else:
            unmatched_html.append(html_file)
    
    print(f"Matched notes: {len(note_contents)}")
    if unmatched_html:
        print(f"Unmatched HTML files ({len(unmatched_html)}): {unmatched_html[:10]}")
    
    # 分类
    categories = defaultdict(list)
    for md_file, info in note_contents.items():
        title = info['title']
        content = info['content']
        category = classify_note(title, content)
        subcategory = get_subcategory(title, content, category)
        
        categories[(category, subcategory)].append({
            'file': md_file,
            'title': title,
            'content': content,
            'full_content': info['full_content'],
            'date': info['date'],
            'time': info['time'],
            'tags': info['tags'],
            'category': category,
            'subcategory': subcategory,
        })
    
    # 打印分类统计
    print("\n=== Category Distribution ===")
    for (cat, sub), items in sorted(categories.items(), key=lambda x: -len(x[1])):
        print(f"  {cat}/{sub}: {len(items)} notes")
    
    # 创建文件夹结构
    folder_map = {
        ('工作', '电力安全'): '工作/电力安全',
        ('工作', '电网营销'): '工作/电网营销',
        ('工作', '供电服务'): '工作/供电服务',
        ('工作', '党建人事'): '工作/党建人事',
        ('工作', '综合工作'): '工作/综合工作',
        ('学习', 'AI与大模型'): '学习/AI与大模型',
        ('学习', '知识管理'): '学习/知识管理',
        ('学习', '读书笔记'): '学习/读书笔记',
        ('学习', '个人成长'): '学习/个人成长',
        ('学习', '综合学习'): '学习/综合学习',
        ('投资', '基金ETF'): '投资/基金ETF',
        ('投资', '消费决策'): '投资/消费决策',
        ('投资', '资产配置'): '投资/资产配置',
        ('投资', '综合投资'): '投资/综合投资',
        ('副业', '自媒体'): '副业/自媒体',
        ('副业', '闲鱼电商'): '副业/闲鱼电商',
        ('副业', '内容创作'): '副业/内容创作',
        ('副业', '综合副业'): '副业/综合副业',
        ('生活', '家庭日常'): '生活/家庭日常',
        ('生活', '医疗健康'): '生活/医疗健康',
        ('生活', '日记记录'): '生活/日记记录',
        ('生活', '综合生活'): '生活/综合生活',
    }
    
    for (cat, sub), rel_path in folder_map.items():
        target_dir = BASE / rel_path
        target_dir.mkdir(parents=True, exist_ok=True)
    
    # 移动文件
    moved = 0
    errors = 0
    for (cat, sub), items in categories.items():
        rel_path = folder_map.get((cat, sub), f'{cat}/其他')
        target_dir = BASE / rel_path
        
        for item in items:
            md_file = item['file']
            src_path = Path(md_file_map.get(md_file, md_file))
            
            if not src_path.exists():
                # 尝试在所有年份目录中查找
                for year_dir in sorted(BASE.iterdir()):
                    if year_dir.is_dir() and year_dir.name.startswith('20'):
                        potential = year_dir / md_file
                        if potential.exists():
                            src_path = potential
                            break
            
            if src_path.exists():
                dest = target_dir / src_path.name
                try:
                    src_path.rename(dest)
                    moved += 1
                except Exception as e:
                    print(f"Error moving {src_path}: {e}")
                    errors += 1
            else:
                print(f"WARNING: Source file not found: {src_path}")
                errors += 1
    
    print(f"\nMoved {moved} files, {errors} errors")
    
    # ===== 生成报告 =====
    
    # 统计信息
    total_stats = defaultdict(int)
    all_dates = []
    category_breakdown = defaultdict(lambda: defaultdict(int))
    keyword_freq = defaultdict(int)
    
    for (cat, sub), items in categories.items():
        total_stats[cat] += len(items)
        category_breakdown[cat][sub] = len(items)
        for item in items:
            if item['date']:
                all_dates.append(item['date'])
            text = (item['title'] + ' ' + item['content']).lower()
            for kw in WORK_KEYWORDS + LEARN_KEYWORDS + INVEST_KEYWORDS + SIDEHUSTLE_KEYWORDS + LIFE_KEYWORDS:
                if kw.lower() in text:
                    keyword_freq[kw] += 1
    
    all_dates.sort()
    
    # 为每个子分类生成报告
    for (cat, sub), items in categories.items():
        if not items:
            continue
        rel_path = folder_map.get((cat, sub), f'{cat}/{sub}')
        report_path = BASE / rel_path / '_报告.md'
        
        titles = [item['title'] for item in items]
        dates = sorted(set(item['date'] for item in items if item['date']))
        
        all_text = ' '.join([item['title'] + ' ' + item['content'] for item in items])
        
        report = f"""# {cat} / {sub} 分析报告

## 概述
- **笔记数量**: {len(items)}
- **时间跨度**: {dates[0]} 至 {dates[-1] if dates else 'N/A'}
- **子分类**: {sub}

## 笔记列表

"""
        sorted_items = sorted(items, key=lambda x: x['date'] or '')
        for i, item in enumerate(sorted_items, 1):
            date_str = f" ({item['date']})" if item['date'] else ""
            report += f"{i}. **{item['title']}**{date_str}\n"
        
        report += f"""
## 主要话题关键词

"""
        word_freq = defaultdict(int)
        for kw_list in [WORK_KEYWORDS, LEARN_KEYWORDS, INVEST_KEYWORDS, SIDEHUSTLE_KEYWORDS, LIFE_KEYWORDS]:
            for kw in kw_list:
                if kw.lower() in all_text.lower():
                    word_freq[kw] += all_text.lower().count(kw.lower())
        
        sorted_words = sorted(word_freq.items(), key=lambda x: -x[1])[:20]
        for word, freq in sorted_words:
            report += f"- {word}: {freq} 次\n"
        
        report += f"""
## 重要发现

"""
        if len(items) > 10:
            report += f"- 该子分类下有 {len(items)} 条笔记，说明这是重点关注的领域\n"
        elif len(items) > 5:
            report += f"- 该子分类下有 {len(items)} 条笔记，属于中等关注领域\n"
        else:
            report += f"- 该子分类下有 {len(items)} 条笔记，建议持续关注并积累\n"
        
        if dates:
            report += f"- 时间跨度从 {dates[0]} 到 {dates[-1]}\n"
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"Report: {report_path} ({len(items)} notes)")
    
    # ===== 总分析报告 =====
    top_cat = max(total_stats.items(), key=lambda x: x[1]) if total_stats else ('未知', 0)
    
    total_report = f"""# 🧠 得到大脑笔记 - 总分析报告

> 自动生成于 2026-07-04
> 数据来源: .sync_index.json (405条笔记)

---

## 一、整体概览

| 指标 | 数值 |
|------|------|
| 笔记总数 | 405 条 |
| 时间跨度 | {all_dates[0]} 至 {all_dates[-1] if all_dates else 'N/A'} |
| 一级分类数 | {len(total_stats)} |
| 二级分类数 | {sum(len(v) for v in category_breakdown.values())} |

## 二、分类统计

### 2.1 一级分类分布

| 分类 | 数量 | 占比 |
|------|------|------|
"""
    for cat, count in sorted(total_stats.items(), key=lambda x: -x[1]):
        pct = count / 405 * 100
        bar = '█' * int(pct / 2) + '░' * (50 - int(pct / 2))
        total_report += f"| {cat} | {count} | {pct:.1f}% | {bar} |\n"
    
    total_report += f"""
### 2.2 各分类详细构成

"""
    for cat, subs in sorted(category_breakdown.items(), key=lambda x: -total_stats[x[0]]):
        total_report += f"**{cat}** ({total_stats[cat]} 条)\n"
        for sub, count in sorted(subs.items(), key=lambda x: -x[1]):
            total_report += f"  - {sub}: {count} 条\n"
        total_report += "\n"
    
    total_report += f"""
## 三、热门话题 TOP 20

| 关键词 | 涉及笔记数 |
|--------|-----------|
"""
    sorted_kw = sorted(keyword_freq.items(), key=lambda x: -x[1])[:20]
    for kw, freq in sorted_kw:
        total_report += f"| {kw} | {freq} |\n"
    
    total_report += f"""
## 四、月度趋势

| 月份 | 笔记数 |
|------|--------|
"""
    month_counts = defaultdict(int)
    for d in all_dates:
        if d:
            month = d[:7]
            month_counts[month] += 1
    for month, count in sorted(month_counts.items()):
        total_report += f"| {month} | {count} |\n"
    
    total_report += f"""
## 五、关键洞察

### 5.1 核心关注领域
- 你的笔记主要集中在 **{top_cat[0]}** 领域（{top_cat[1]} 条，占 {top_cat[1]/405*100:.1f}%），这是你最核心的关注方向
- 其次是 **{sorted(total_stats.items(), key=lambda x: -x[1])[1][0] if len(total_stats)>1 else 'N/A'}** 领域

### 5.2 时间特征
- 笔记跨越 {len(month_counts)} 个月，说明持续记录的习惯已经养成
- {'2026年2月是笔记高峰期' if month_counts.get('2026-02', 0) == max(month_counts.values()) else ''}

### 5.3 建议
1. **知识体系化**: 将同类笔记建立链接，形成知识网络
2. **跨领域融合**: 关注 AI+副业、投资+消费心理等交叉领域
3. **定期回顾**: 每月回顾一次笔记，提炼可复用的方法论
4. **行动转化**: 将笔记中的洞察转化为实际行动计划

---

*本报告由自动化工具生成，仅供参考*
"""
    
    with open(BASE / '_总分析报告.md', 'w', encoding='utf-8') as f:
        f.write(total_report)
    print(f"\nTotal report: {BASE / '_总分析报告.md'}")
    
    # 清理临时脚本
    os.remove(BASE / 'classify_notes.py')
    print("Cleaned up classify_notes.py")
    
    print("\n=== DONE ===")

if __name__ == '__main__':
    main()
