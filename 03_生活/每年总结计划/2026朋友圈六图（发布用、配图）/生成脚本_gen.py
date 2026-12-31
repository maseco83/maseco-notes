# -*- coding: utf-8 -*-
"""生成 2026 年度总结朋友圈六图（HTML → 1080x1440 PNG，chrome-headless-shell 截图）"""
import os, subprocess

OUT = "/Users/xsx/.hermes/cache/scratch/review2026"
os.makedirs(OUT, exist_ok=True)
CHROME = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell"
)

CSS = """
* { margin:0; padding:0; box-sizing:border-box; }
html,body { width:1080px; height:1440px; overflow:hidden; }
body {
  background:#F5F0E4; color:#211C15;
  font-family:"Songti SC","STSong","PingFang SC",serif;
  -webkit-font-smoothing:antialiased;
}
.card { width:1080px; height:1440px; padding:78px 88px 66px; display:flex; flex-direction:column; position:relative; }
.rule { height:2px; background:#211C15; opacity:.85; }
.top { display:flex; justify-content:space-between; align-items:baseline; font-family:"PingFang SC",sans-serif;
       font-size:24px; letter-spacing:.22em; color:#7A6F60; padding-bottom:18px; }
.top b { font-weight:500; color:#211C15; letter-spacing:.18em; }
.body { flex:1; display:flex; flex-direction:column; padding-top:46px; }
.foot { display:flex; justify-content:space-between; align-items:center; font-family:"PingFang SC",sans-serif;
        font-size:22px; letter-spacing:.2em; color:#8B8071; padding-top:22px; border-top:1.5px solid #C9BFAC; }
.kicker { font-family:"PingFang SC",sans-serif; font-size:26px; letter-spacing:.3em; color:#A6331F; margin-bottom:26px; }
h1 { font-size:136px; font-weight:700; letter-spacing:.04em; line-height:1.12; }
h1 em { font-style:normal; color:#A6331F; }
.lead { font-size:36px; line-height:1.95; color:#3A332A; margin-top:40px; letter-spacing:.02em; }
.cover { justify-content:space-between; }
.cover .body { justify-content:center; }
.stats { display:flex; border-top:2px solid #211C15; border-bottom:1.5px solid #C9BFAC; margin-bottom:34px; }
.stat { flex:1; padding:30px 0 28px; text-align:center; border-left:1.5px solid #C9BFAC; }
.stat:first-child { border-left:none; }
.stat .n { font-size:62px; font-weight:700; letter-spacing:.01em; }
.stat .n small { font-size:28px; font-weight:400; margin-left:4px; }
.stat .t { font-family:"PingFang SC",sans-serif; font-size:22px; color:#7A6F60; margin-top:10px; letter-spacing:.12em; }
h2 { font-size:54px; font-weight:700; letter-spacing:.04em; }
h3 { font-size:36px; font-weight:400; color:#5E5445; margin-top:14px; letter-spacing:.06em; }
.hd { border-bottom:2px solid #211C15; padding-bottom:26px; margin-bottom:14px; }
.row { display:flex; gap:26px; padding:26px 0; border-bottom:1.5px solid #D8CFBC; align-items:flex-start; }
.row:last-child { border-bottom:none; }
.row .k { width:132px; flex:0 0 132px; font-size:36px; font-weight:700; letter-spacing:.06em; }
.chip { display:inline-block; font-family:"PingFang SC",sans-serif; font-size:21px; letter-spacing:.1em;
        padding:5px 14px; border:1.5px solid #A6331F; color:#A6331F; border-radius:2px; margin-bottom:12px; }
.chip.ok { border-color:#3F5B3A; color:#3F5B3A; }
.row .txt { font-size:30px; line-height:1.72; color:#3A332A; }
.path { display:flex; align-items:center; gap:20px; margin-top:44px; font-family:"PingFang SC",sans-serif; font-size:29px; letter-spacing:.08em; }
.path span { padding:14px 22px; border:1.5px solid #211C15; }
.path i { font-style:normal; color:#A6331F; font-size:30px; }
.p { font-size:32px; line-height:1.9; color:#3A332A; margin-top:38px; letter-spacing:.01em; }
.quote { margin-top:40px; padding:34px 38px; background:#EFE8D8; border-left:6px solid #A6331F; }
.quote p { font-size:38px; line-height:1.72; font-weight:700; letter-spacing:.02em; }
.quote p + p { margin-top:18px; font-weight:400; font-size:32px; color:#4A4136; }
.blk { margin-top:40px; }
.blk .lab { font-family:"PingFang SC",sans-serif; font-size:23px; letter-spacing:.24em; color:#A6331F; margin-bottom:18px; }
.tl { display:flex; gap:24px; padding:14px 0; font-size:30px; line-height:1.6; align-items:baseline; }
.tl .w { flex:0 0 116px; font-weight:700; color:#211C15; }
.grid { display:grid; grid-template-columns:1fr 1fr; gap:26px; margin-top:38px; }
.cell { border:1.5px solid #C9BFAC; background:#F8F4EA; padding:26px 26px 24px; display:flex; flex-direction:column; min-height:196px; }
.cell .t { font-size:34px; font-weight:700; letter-spacing:.03em; margin-bottom:12px; }
.cell .d { font-size:26px; line-height:1.68; color:#4A4136; }
.refl { margin-top:30px; }
.refl .it { padding:20px 0; border-bottom:1.5px solid #D8CFBC; font-size:31px; line-height:1.7; }
.refl .it b { font-weight:700; }
.plan { margin-top:34px; }
.plan .it { display:flex; gap:22px; padding:16px 0; align-items:baseline; font-size:30px; line-height:1.65; }
.plan .it span { flex:0 0 150px; font-weight:700; letter-spacing:.04em; }
.close { margin-top:auto; padding-top:34px; }
.h2b { margin-top:38px; }
.thx { margin-top:14px; font-size:29px; line-height:1.7; color:#3A332A; }
.card6 .refl .it { font-size:29px; padding:16px 0; }
.card6 .plan .it { font-size:29px; padding:12px 0; }
.card6 .close .big { font-size:42px; }
.card6 .close .end { font-size:36px; margin-top:26px; }
.card6 h2 { font-size:46px; }
.card6 .body { padding-top:30px; }
.card6 .h2b { margin-top:30px; }
.card6 .refl .it { font-size:27px; padding:12px 0; line-height:1.62; }
.card6 .thx { font-size:27px; line-height:1.62; margin-top:8px; }
.card6 .plan { margin-top:6px; }
.card6 .plan .it { font-size:27px; padding:9px 0; line-height:1.55; }
.card6 .plan .it span { flex:0 0 132px; }
.card6 .close { padding-top:22px; }
.card6 .close .big { font-size:38px; line-height:1.55; }
.card6 .close .end { font-size:33px; margin-top:20px; line-height:1.6; }
.card6 .foot { padding-top:16px; }
.card2 .body { padding-top:36px; }
.card2 .row { padding:20px 0; }
.card2 .row .txt { font-size:29px; line-height:1.66; }
.card2 .chip { margin-bottom:8px; }
.card2 h3 { margin-top:10px; }
.close .big { font-size:46px; font-weight:700; line-height:1.6; letter-spacing:.03em; }
.close .end { margin-top:34px; font-size:40px; letter-spacing:.06em; }
.close .end em { font-style:normal; color:#A6331F; }
"""


def top(n):
    return f'<div class="top"><b>2026 年度总结</b><span>0{n} / 06</span></div><div class="rule"></div>'


def foot(left):
    return f'<div class="foot"><span>{left}</span><span>2026.12.31</span></div>'


card1 = f"""
<div class="card cover">
  {top(1)}
  <div class="body">
    <div class="kicker">回顾 2026 · 展望 2027</div>
    <h1>换轨与<br><em>照镜</em></h1>
    <p class="lead">2026 年，是换轨与照镜并行的一年。<br>有收获，有狼狈，也有看清自己之后的踏实。</p>
  </div>
  <div class="stats">
    <div class="stat"><div class="n">51<small>篇</small></div><div class="t">周记</div></div>
    <div class="stat"><div class="n">10<small>万字</small></div><div class="t">全年写作</div></div>
    <div class="stat"><div class="n">3<small>个月</small></div><div class="t">基层挂职</div></div>
    <div class="stat"><div class="n">-4<small>%</small></div><div class="t">全年投资收益</div></div>
  </div>
  <div class="foot"><span>2026 年回顾及 2027 年展望</span><span>01 / 06</span></div>
</div>
"""

card2 = f"""
<div class="card card2">
  {top(2)}
  <div class="body">
    <div class="hd"><h2>一、计划回顾</h2><h3>年初立的五个目标，年底逐条对账</h3></div>
    <div class="row"><div class="k">运动</div><div class="txt"><span class="chip">未达</span><br>10 公里挑战没跑成；九月下旬才开始饭后走路，十月起加了快走，主动运动基本为零。</div></div>
    <div class="row"><div class="k">减重</div><div class="txt"><span class="chip">未达</span><br>最后一天称的是 176.4 斤，比年初的 172 斤还重，更不要说减到 82 公斤了。</div></div>
    <div class="row"><div class="k">学习</div><div class="txt"><span class="chip">未达</span><br>读了几年终于把《穷查理宝典》读完，另外读完《解忧杂货店》；量不够，深度也不够。</div></div>
    <div class="row"><div class="k">投资</div><div class="txt"><span class="chip ok">跑赢</span><br>全年收益率约 −4%，同期沪深 300 跌 13.91%，跑赢约 9 个百分点，但离 8% 的目标仍远。</div></div>
    <div class="row"><div class="k">写作</div><div class="txt"><span class="chip ok">达标</span><br>全年 51 篇周记、约 10 万字，是去年的四倍，从流水账写成了“工作—生活—健康—思考”的固定结构。</div></div>
  </div>
  {foot("计划回顾")}
</div>
"""

card3 = f"""
<div class="card">
  {top(3)}
  <div class="body">
    <div class="hd"><h2>（一）工作</h2><h3>赛道转换见短板，一线挂职照自身</h3></div>
    <div class="path"><span>作业安全管理</span><i>→</i><span>迎检专班</span><i>→</i><span>基层挂职</span></div>
    <p class="p">挂职这三个月，是从“看”到“接”：班组职责调研，从班组管理、奖惩机制到职责界面，一个班组一个班组走；了解催费流程，也参与到现场催费里，从具体事务中学。</p>
    <div class="quote">
      <p>挂职不是去镀金，是去照镜子。<br>照出的是不主动、不敢说、怕担事。</p>
      <p>管理不是坐在办公室看报表，是能跟人说上话、把队伍带起来。</p>
    </div>
  </div>
  {foot("要事总结 · 工作")}
</div>
"""

card4 = f"""
<div class="card">
  {top(4)}
  <div class="body">
    <div class="hd"><h2>（二）自我发展</h2><h3>AI 从偶尔用变成天天用，健康管理却亮了红灯</h3></div>
    <div class="blk">
      <div class="lab">AI 这一年</div>
      <div class="tl"><div class="w">年初</div><div>用豆包等工具编一下文字材料</div></div>
      <div class="tl"><div class="w">三月</div><div>开始用 AI 搭了个知识库</div></div>
      <div class="tl"><div class="w">六月</div><div>为了用本地大模型保障资料保密，花一万多块买了台电脑，也开始了解 Hermes 等 agent</div></div>
      <div class="tl"><div class="w">下半年</div><div>AI 进了公文、材料和生活工作记录；也会焦虑——没有 AI 帮忙，这些事我还能不能做？</div></div>
    </div>
    <div class="blk">
      <div class="lab">身体这一年</div>
      <div class="tl"><div class="w">体重</div><div>在 174 至 178 斤之间反复，饮食自律不足是主因</div></div>
      <div class="tl"><div class="w">年底</div><div>血糖突然大幅异常，才意识到对自己还是有些放纵</div></div>
      <div class="tl"><div class="w">洗牙</div><div>人生第一次，牙齿是要用一辈子的</div></div>
    </div>
    <div class="quote"><p>工作再急，也得先顾着自己的身体。</p></div>
  </div>
  {foot("要事总结 · 自我发展")}
</div>
"""

card5 = f"""
<div class="card">
  {top(5)}
  <div class="body">
    <div class="hd"><h2>（三）生活</h2><h3>勇于担当家庭责任，温情陪伴筑后盾</h3></div>
    <div class="grid">
      <div class="cell"><div class="t">女儿上初中</div><div class="d">开始住校，周日晚上送去学校，家里一下空落落的，也开始学着放手</div></div>
      <div class="cell"><div class="t">儿子的十一月</div><div class="d">不小心摔到手指骨折，也确实吓了一跳</div></div>
      <div class="cell"><div class="t">广西自驾 8 天</div><div class="d">约 2300 公里，最美的是渠洋湖，站在山顶环顾整个湖</div></div>
      <div class="cell"><div class="t">北京·内蒙古 8 天 7 夜</div><div class="d">草原上的越野车穿越，是孩子们最喜欢的一段</div></div>
      <div class="cell"><div class="t">父母这一年</div><div class="d">妈妈心悸住院、又确诊甲流；爸爸住院后把几十年的烟戒了，结石又跑了三趟急诊</div></div>
      <div class="cell"><div class="t">钱的事</div><div class="d">长线旅行支出占比高，收支总体平稳；投资小亏，跑赢沪深 300</div></div>
    </div>
  </div>
  {foot("要事总结 · 生活")}
</div>
"""

card6 = f"""
<div class="card card6">
  {top(6)}
  <div class="body">
    <h2>三、自我反思</h2>
    <div class="refl">
      <div class="it"><b>执行不力，计划落空。</b>运动、减重、读书三条线都未达预期，不是没时间，是没把动作变成习惯。</div>
      <div class="it"><b>重心偏移，健康失守。</b>把太多精力放在工作与焦虑上，对身体的小信号一拖再拖。管理别人之前，先要从管住自己开始。</div>
    </div>
    <h2 class="h2b">四、感谢</h2>
    <p class="thx">感谢妻子独自扛起家里老小的事，感谢两个孩子、同事、领导与前辈，也感谢父母的理解与牵挂。</p>
    <h2 class="h2b">五、2027 年计划</h2>
    <div class="plan">
      <div class="it"><span>工作</span><div>挂职期满见成效：指标跟出变化，职责调研汇成方案</div></div>
      <div class="it"><span>自我发展</span><div>完读 6 本书 · 周记不少于 51 篇 · 减重到 168 斤</div></div>
      <div class="it"><span>生活</span><div>每周一次家庭户外 · 全年 1 次长途、1–2 次周边游</div></div>
    </div>
    <div class="close">
      <div class="big">2026 年的沉淀与遗憾，<br>都是 2027 年前行的底子。</div>
      <div class="end">新年的钟声即将敲响。<br><em>2026，再见！2027，你好啊！</em></div>
    </div>
  </div>
  {foot("自我反思 · 感谢 · 2027 计划")}
</div>
"""

cards = [card1, card2, card3, card4, card5, card6]

for i, c in enumerate(cards, 1):
    probe = """<script>window.addEventListener('load',function(){var f=document.querySelector('.foot').getBoundingClientRect();var b=document.querySelector('.body');document.title='footBottom='+Math.round(f.bottom)+' bodyScroll='+b.scrollHeight+' bodyClient='+b.clientHeight;});</script>"""
    html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>{CSS}</style></head>
<body>{c}{probe}</body></html>"""
    hp = f"{OUT}/card{i}.html"
    open(hp, "w", encoding="utf-8").write(html)
    png = f"{OUT}/{i:02d}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=1", "--window-size=1080,1440",
                    f"--screenshot={png}", "file://" + hp],
                   check=True, capture_output=True)
    print("shot", png, os.path.getsize(png))
