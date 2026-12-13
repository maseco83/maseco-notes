#!/usr/bin/env python3
"""
智能分类整理得到大脑笔记脚本
- 读取405条笔记
- 基于标题和内容关键词分类
- 移动到对应文件夹
- 生成分析报告
"""

import os
import json
import re
from collections import defaultdict
from pathlib import Path

BASE = Path('/Users/xsx/maseco-notes/maseco-notes/03_生活/🧠_得到大脑笔记')
SYNC_INDEX = BASE / '.sync_index.json'

# 分类规则
WORK_KEYWORDS = [
    '电力', '供电', '安全', '营销', '党建', '会议', '迎检', '竞聘', '电网',
    '工作', '岗位', '分工', '主任', '书记', '汇报', '检查', '考核', '绩效',
    '安全生产', '安全管理', '事故', '隐患', '整改', '值班', '排班',
    '客服', '12398', '投诉', '服务评价', '用户签收', '月度营销',
    '党委', '纪检', '廉洁', '作风', '纪律', '支部', '党员', '党课',
    '迎检', '督查', '巡视', '审计', '安全大检查', '问题反馈',
    '责任伦理', '结果导向', '职场', '职场思考', '岗位调整', '工作压力',
    '马主任', '马伯庸', '竞聘', '述职', '年终', '总结报告',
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
    '消费决策', '消费心理', '消费现象', '消费观念', '消费',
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
    '日记写作', '写作原则', '写作实践', '日记',
    '内容', '内容整理', '信息整理', '内容输出', '内容创作',
    '创业输出', '个人突破', '创业方式',
    '流量焦虑', '知识资产积累',
    'AI工具在副业', '副业应用',
    '纪念日', '历史故事', '内容创作',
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
    '家庭日常', '家人', '希望', '早点回家', '时间安排',
    '未来', '最有价值', '五种人',
    '海豹突击队', '无器械', '居家健身', '全身训练',
    '功能性', '健康状态', '腿部状态', '紧绷',
    '假期', '春节假期', '九天', '活动记录',
    '最后一天', '假期最后一天',
    '初体验', '思考', '语音日记',
    '明天', '今天', '昨天', '晚上', '早上', '午后',
    '日记',
    'Get笔记', 'get笔记',
]

OTHER_KEYWORDS = []

def classify_note(title, content):
    """基于标题和内容进行分类"""
    text = (title + ' ' + content).lower()
    
    scores = defaultdict(int)
    
    # 计算各分类得分
    for kw in WORK_KEYWORDS:
        if kw.lower() in text:
            scores['工作'] += 2
    
    for kw in LEARN_KEYWORDS:
        if kw.lower() in text:
            scores['学习'] += 2
    
    for kw in INVEST_KEYWORDS:
        if kw.lower() in text:
            scores['投资'] += 2
    
    for kw in SIDEHUSTLE_KEYWORDS:
        if kw.lower() in text:
            scores['副业'] += 2
    
    for kw in LIFE_KEYWORDS:
        if kw.lower() in text:
            scores['生活'] += 2
    
    # 找最高分
    if not scores:
        return '其他'
    
    max_score = max(scores.values())
    top_cats = [cat for cat, sc in scores.items() if sc == max_score]
    
    # 如果有多个并列，按优先级排序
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
    
    # 读取所有笔记内容
    note_contents = {}
    note_paths = {}
    
    for note in notes:
        note_file = note.get('note_file', '')
        if not note_file:
            continue
        
        # 查找对应的md文件
        for year_dir in BASE.iterdir():
            if year_dir.is_dir() and year_dir.name.startswith('20'):
                md_file = year_dir / note_file.replace('.html', '.md')
                if md_file.exists():
                    note_paths[note_file] = str(md_file)
                    with open(md_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    # 截断内容以便快速分类（取前2000字）
                    note_contents[note_file] = content[:2000]
                    break
    
    print(f"Found {len(note_contents)} note files")
    
    # 分类
    categories = defaultdict(list)
    for note_file, content in note_contents.items():
        title = note.get('title', '') if (note := next((n for n in notes if n['note_file'] == note_file), None)) else ''
        category = classify_note(title, content)
        subcategory = get_subcategory(title, content, category)
        
        categories[(category, subcategory)].append({
            'file': note_file,
            'title': title,
            'content': content,
            'category': category,
            'subcategory': subcategory,
        })
    
    # 打印分类统计
    for (cat, sub), items in sorted(categories.items()):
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
    
    # 创建所有目标文件夹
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
            src = Path(item['file'].replace('.html', '.md'))
            # 先找到源文件的完整路径
            src_path = None
            for note_file_key, note_path in note_paths.items():
                if note_file_key == item['file']:
                    src_path = Path(note_path)
                    break
            
            if src_path and src_path.exists():
                dest = target_dir / src_path.name
                try:
                    src_path.rename(dest)
                    moved += 1
                except Exception as e:
                    print(f"Error moving {src_path}: {e}")
                    errors += 1
            else:
                # 尝试直接查找
                for year_dir in BASE.parent.iterdir():
                    if year_dir.is_dir() and year_dir.name.startswith('20'):
                        potential_src = year_dir / src_path.name
                        if potential_src.exists():
                            dest = target_dir / potential_src.name
                            try:
                                potential_src.rename(dest)
                                moved += 1
                            except Exception as e:
                                print(f"Error moving {potential_src}: {e}")
                                errors += 1
                            break
    
    print(f"\nMoved {moved} files, {errors} errors")
    
    # 生成各类别分析报告
    report_data = {}
    for (cat, sub), items in categories.items():
        report_data[(cat, sub)] = items
    
    # 生成每个子分类的报告
    for (cat, sub), items in report_data.items():
        if not items:
            continue
        rel_path = folder_map.get((cat, sub), f'{cat}/{sub}')
        report_path = BASE / rel_path / '_报告.md'
        
        titles = [item['title'] for item in items]
        dates = []
        for item in items:
            # 从文件名或内容中提取日期
            for note in notes:
                if note['note_file'] == item['file']:
                    dates.append(note.get('date', ''))
                    break
        
        dates.sort()
        
        # 关键词统计
        all_text = ' '.join([item['title'] + ' ' + item['content'] for item in items])
        
        report = f"""# {cat} / {sub} 分析报告

## 概述
- **笔记数量**: {len(items)}
- **时间跨度**: {dates[0]} 至 {dates[-1] if dates else 'N/A'}
- **子分类**: {sub}

## 笔记列表

"""
        for i, item in enumerate(sorted(items, key=lambda x: x['title']), 1):
            report += f"{i}. **{item['title']}**\n"
        
        report += f"""
## 主要话题

"""
        # 提取高频词
        word_freq = defaultdict(int)
        for kw_list in [WORK_KEYWORDS, LEARN_KEYWORDS, INVEST_KEYWORDS, SIDEHUSTLE_KEYWORDS, LIFE_KEYWORDS]:
            for kw in kw_list:
                if kw.lower() in all_text.lower():
                    word_freq[kw] += all_text.lower().count(kw.lower())
        
        sorted_words = sorted(word_freq.items(), key=lambda x: -x[1])[:15]
        for word, freq in sorted_words:
            report += f"- {word}: 出现 {freq} 次\n"
        
        report += f"""
## 重要发现

"""
        if len(items) > 5:
            report += "- 该分类下有较多笔记，说明这是你关注的重点领域之一\n"
        if dates:
            report += f"- 笔记时间跨度约 {(dates[-1] if dates else '')}，覆盖了较长时间段\n"
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"Generated report: {report_path}")
    
    # 生成总分析报告
    total_stats = defaultdict(int)
    all_dates = []
    all_titles = []
    category_breakdown = defaultdict(lambda: defaultdict(int))
    keyword_freq = defaultdict(int)
    
    for (cat, sub), items in categories.items():
        total_stats[cat] += len(items)
        category_breakdown[cat][sub] = len(items)
        for item in items:
            all_titles.append(item['title'])
            for note in notes:
                if note['note_file'] == item['file']:
                    all_dates.append(note.get('date', ''))
                    break
    
    all_dates.sort()
    
    # 统计关键词
    for cat, items in categories.items():
        for item in items:
            text = (item['title'] + ' ' + item['content']).lower()
            for kw in WORK_KEYWORDS + LEARN_KEYWORDS + INVEST_KEYWORDS + SIDEHUSTLE_KEYWORDS + LIFE_KEYWORDS:
                if kw.lower() in text:
                    keyword_freq[kw] += 1
    
    total_report = f"""# 🧠 得到大脑笔记 - 总分析报告

## 一、整体统计

- **笔记总数**: 405 条
- **时间跨度**: {all_dates[0]} 至 {all_dates[-1] if all_dates else 'N/A'}
- **涉及分类**: {len(total_stats)} 个一级分类

## 二、各类别数量及占比

| 分类 | 数量 | 占比 |
|------|------|------|
"""
    for cat, count in sorted(total_stats.items(), key=lambda x: -x[1]):
        pct = count / 405 * 100
        total_report += f"| {cat} | {count} | {pct:.1f}% |\n"
    
    total_report += f"""
## 三、各分类详细子项

"""
    for cat, subs in category_breakdown.items():
        total_report += f"### {cat}\n"
        for sub, count in sorted(subs.items(), key=lambda x: -x[1]):
            total_report += f"- {sub}: {count} 条\n"
        total_report += "\n"
    
    total_report += f"""
## 四、热门话题 TOP 20

"""
    sorted_keywords = sorted(keyword_freq.items(), key=lambda x: -x[1])[:20]
    for kw, freq in sorted_keywords:
        total_report += f"- **{kw}**: {freq} 条笔记\n"
    
    total_report += f"""
## 五、时间趋势分析

"""
    # 按月份统计
    month_counts = defaultdict(int)
    for d in all_dates:
        if d:
            month = d[:7]  # YYYY-MM
            month_counts[month] += 1
    
    for month, count in sorted(month_counts.items()):
        total_report += f"- {month}: {count} 条\n"
    
    total_report += f"""
## 六、关键洞察与建议

### 1. 知识积累方向
"""
    # 找出最大的分类
    top_cat = max(total_stats.items(), key=lambda x: x[1])
    total_report += f"- 你的笔记主要集中在 **{top_cat[0]}** 领域（{top_cat[1]} 条），说明这是你当前最关注的方向\n"
    
    total_report += f"""
### 2. 学习成长建议
- 定期回顾笔记，提炼可复用的方法论
- 关注跨领域的知识关联（如AI+副业、投资+消费心理）
- 建立笔记之间的链接，形成知识网络

### 3. 行动建议
- 对于笔记较多的领域，可以制定系统性的学习计划
- 对于笔记较少的领域，可以尝试增加相关内容的学习和记录
- 定期整理和归档旧笔记，保持知识库的整洁

---

*报告生成时间: 2026-07-04*
*数据来源: 🧠_得到大脑笔记/.sync_index.json*
"""
    
    with open(BASE / '_总分析报告.md', 'w', encoding='utf-8') as f:
        f.write(total_report)
    print(f"\nGenerated total report: {BASE / '_总分析报告.md'}")
    
    print("\n=== Classification Summary ===")
    for cat, count in sorted(total_stats.items(), key=lambda x: -x[1]):
        print(f"  {cat}: {count}")

if __name__ == '__main__':
    main()
