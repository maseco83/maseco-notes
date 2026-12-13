// Test what new Date() does with each unique deadline string
const deadlines = [
  "6/16 视频会 / 6/22 表盖3D打印",
  "7.2形成初稿，待完善（杨完成）",
  "7.8分析报告 / 7.14联开 / 后续跟进",
  "—",
  "",
  "早 8 月 / 迟 10 月",
  "6/22 收清单初稿 / 月底启动",
  "本周内",
  "7.10初稿",
  "7.16 上报省公司（待通知上系统）",
  "7.24 9:00, 1913会议室",
  "7.16 现场调研",
];

for (const dl of deadlines) {
  const d = new Date(dl);
  const is_valid = !isNaN(d);
  if (is_valid) {
    console.log(JSON.stringify(dl).padEnd(55), "=>", d.toISOString().slice(0, 10), "valid=true");
  } else {
    console.log(JSON.stringify(dl).padEnd(55), "=> INVALID");
  }
}
