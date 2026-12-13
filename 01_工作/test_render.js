// Simulate browser JS renderCalendar with Node
const today = new Date('2026-07-22T00:00:00');
const startDate = new Date(today);
startDate.setDate(startDate.getDate() - 15); // July 7, 2026

// All active tasks with raw deadlines from Obsidian
const tasks = [
  {id:'task-01', created:'2026-06-19', deadline:'6/16 视频会 / 6/22 表盖3D打印', status:'progress'},
  {id:'task-02', created:'2026-07-20', deadline:'7.2形成初稿，待完善（杨完成）', status:'progress'},
  {id:'task-05', created:'2026-07-20', deadline:'7.8分析报告 / 7.14联开 / 后续跟进', status:'progress'},
  {id:'task-06', created:'2026-06-19', deadline:'—', status:'progress'},
  {id:'task-08', created:'2026-06-19', deadline:'—', status:'backlog'},
  {id:'task-09', created:'2026-06-19', deadline:'早 8 月 / 迟 10 月', status:'progress'},
  {id:'task-11', created:'2026-06-19', deadline:'6/22 收清单初稿 / 月底启动', status:'progress'},
  {id:'task-14', created:'2026-07-20', deadline:'—', status:'progress'},
  {id:'task-15', created:'2026-07-20', deadline:'—', status:'progress'},
  {id:'task-17', created:'2026-06-22', deadline:'本周内', status:'progress'},
  {id:'task-20', created:'2026-07-20', deadline:'7.10初稿', status:'progress'},
  {id:'task-29', created:'2026-07-20', deadline:'7.16 上报省公司（待通知上系统）', status:'progress'},
  {id:'task-31', created:'2026-07-20', deadline:'—', status:'progress'},
  {id:'task-33', created:'2026-07-20', deadline:'7.24 9:00, 1913会议室', status:'progress'},
  {id:'task-34', created:'2026-07-20', deadline:'7.16 现场调研', status:'progress'},
  {id:'task-35', created:'2026-07-20', deadline:'', status:'progress'},
  {id:'task-38', created:'2026-07-21', deadline:'', status:'progress'},
];

// Filter active
const activeTasks = tasks.filter(t => t.status !== 'done' && t.status !== 'abandoned');

// Calculate totalDays using only what Node can parse
let maxDate = new Date(today);
for (const t of activeTasks) {
  let te;
  if (t.deadline) {
    const d = new Date(t.deadline);
    te = isNaN(d) ? (t.created ? new Date(t.created) : today) : d;
  } else {
    te = new Date(t.created || today);
  }
  if (te > maxDate) maxDate = new Date(te);
}
maxDate.setDate(maxDate.getDate() + 30);
const totalDays = Math.ceil((maxDate - startDate) / 86400000) + 1;

console.log(`Node: startDate=${startDate.toISOString().slice(0,10)} maxDate=${maxDate.toISOString().slice(0,10)} totalDays=${totalDays}\n`);

// Browser simulation: in Chrome, new Date("6/22 ...") parses as June 22
// We need to extract MM/DD patterns that browsers accept
function browserDate(str) {
  if (!str || str === '' || str === '—') return NaN;
  
  // Try ISO first
  let isoMatch = str.match(/^(\d{4})-(\d{1,2})-(\d{1,2})/);
  if (isoMatch) return new Date(+isoMatch[1], +isoMatch[2]-1, +isoMatch[3]);
  
  // Slash format: M/D or MM/DD (browser lenient - stops at space after number)
  let slashMatch = str.match(/^(\d{1,2})\/(\d{1,2})/);
  if (slashMatch) {
    const m = +slashMatch[1], d = +slashMatch[2];
    if (m >= 1 && m <= 12 && d >= 1 && d <= 31) return new Date(today.getFullYear(), m-1, d);
  }
  
  // Everything else is garbage → NaN (same as Node)
  return NaN;
}

let renderedCount = 0, skippedCount = 0;

console.log('=== BROWSER SIMULATION ===\n');
for (const t of activeTasks) {
  const taskStart = t.created ? new Date(t.created) : today;
  
  // Line 1266: const taskEnd = t.deadline ? new Date(t.deadline) : today;
  const rawDeadline = t.deadline;
  let taskEnd;
  if (rawDeadline) {
    const parsed = browserDate(rawDeadline);
    if (!isNaN(parsed)) {
      taskEnd = parsed;
    } else {
      // Invalid date → falls through like browser would
      taskEnd = new Date(today);
    }
  } else {
    taskEnd = new Date(today);
  }
  
  if (taskEnd < taskStart) taskEnd.setTime(taskStart.getTime());
  
  const startDiffMs = taskStart.getTime() - startDate.getTime();
  const startOffsetDays = startDiffMs / (1000 * 60 * 60 * 24);
  const endOffsetDays = (taskEnd.getTime() - startDate.getTime()) / (1000 * 60 * 60 * 24);
  
  const dlParsed = isNaN(browserDate(rawDeadline)) ? 'N/A→today' : browserDate(rawDeadline).toISOString().slice(0,10);
  
  let skipReason = null;
  if (endOffsetDays < 0) {
    skipReason = 'SKIPPED (endOffsetDays=' + endOffsetDays.toFixed(1) + ')';
    skippedCount++;
  } else if (startOffsetDays > totalDays) {
    skipReason = 'SKIPPED (startOffsetDays=' + startOffsetDays.toFixed(1) + ')';
    skippedCount++;
  }
  
  if (!skipReason) {
    const visibleDuration = Math.max(1, Math.min(totalDays, endOffsetDays) - Math.max(0, startOffsetDays));
    const widthPx = Math.ceil(visibleDuration) * 44;
    const heightPx = 24;
    renderedCount++;
    skipReason = `RENDER (w=${widthPx}px)`;
  }
  
  console.log(`${t.id.padEnd(10)} | dl_raw=${JSON.stringify(rawDeadline).padEnd(35)} | created=${t.created} | dl_parsed=${dlParsed} | sOff=${startOffsetDays.toFixed(1)} | eOff=${endOffsetDays.toFixed(1)} | ${skipReason}`);
}

console.log(`\nResult: Rendered=${renderedCount}, Skipped=${skippedCount}, Active=${activeTasks.length}`);
