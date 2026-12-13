import openpyxl
from pathlib import Path

base = Path('/Users/xsx/Desktop/20260827纪委需要调取2013年至2019年期间市场营销工程项目/4.报出资料')
template_path = Path('/Users/xsx/Desktop/20260827纪委需要调取2013年至2019年期间市场营销工程项目/1.工作通知/项目清单（模板).xlsx')
output_path = Path('/Users/xsx/Desktop/项目清单_营销工程类.xlsx')

def parse_year(filename):
    """从文件名提取年份"""
    for y in range(2013, 2020):
        if str(y) in filename:
            return y
    return None

def process_jg(file_path, year):
    """处理技改表"""
    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    
    header_row = None
    for i, row in enumerate(rows):
        if row and row[0] == '序号':
            header_row = i
            break
    
    if header_row is None:
        wb.close()
        return []
    
    results = []
    for row in rows[header_row+1:]:
        if not row or not row[0] or row[0] in ['合计', '其中:', '公司总部决策-小计', '分子公司决策-小计', '三级单位决策-小计', '续建项目', '新建项目', '重点项目', '一般项目']:
            continue
        
        try:
            seq = int(row[0])
            name = row[1]
            code = row[2]
            category = row[12]  # 项目类别
            
            if category != '工程类':
                continue
            
            construction_unit = row[5]
            plan_time = row[30]
            total_invest = row[20]
            annual_invest = row[21]
            dept = row[9]
            nature = row[10]
            source = row[19]
            adjust_type = row[34]
            remark = row[35]
            
            results.append({
                '序号': seq,
                '项目名称': name,
                '项目类别': '工程类',
                '项目编号': code,
                '立项时间': year,
                '项目中标时间': None,
                '项目合同金额': total_invest,
                '项目结算金额': None,
                '建设单位名称': construction_unit,
                '施工单位名称': None,
                '项目合同编号': None,
                '分包单位（如有）': None,
                '分包金额（如有）': None,
                '备注': f"来源:技改{year}年; 申请部门:{dept}; 建设性质:{nature}; 资金来源:{source}; 调整类别:{adjust_type}" + (f"; {remark}" if remark else ''),
            })
        except Exception as e:
            print(f"Error processing row {row[0]}: {e}")
            continue
    
    wb.close()
    return results

def process_xl(file_path, year):
    """处理修理表"""
    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    
    header_row = None
    for i, row in enumerate(rows):
        if row and row[0] == '序号':
            header_row = i
            break
    
    if header_row is None:
        wb.close()
        return []
    
    results = []
    for row in rows[header_row+1:]:
        if not row or not row[0] or row[0] in ['合计', '其中:', '公司总部决策-小计', '分子公司决策-小计', '三级单位决策-小计', '续建项目', '新建项目']:
            continue
        
        try:
            seq = int(row[0])
            name = row[1]
            code = row[2]
            
            construction_unit = row[19]
            total_invest = row[9]
            dept = row[20]
            nature = row[3]
            jurisdiction = row[7]
            remark = row[22]
            adjust_type = row[21]
            
            results.append({
                '序号': seq,
                '项目名称': name,
                '项目类别': '修理类',
                '项目编号': code,
                '立项时间': year,
                '项目中标时间': None,
                '项目合同金额': total_invest,
                '项目结算金额': None,
                '建设单位名称': construction_unit,
                '施工单位名称': None,
                '项目合同编号': None,
                '分包单位（如有）': None,
                '分包金额（如有）': None,
                '备注': f"来源:修理{year}年; 申请部门:{dept}; 建设性质:{nature}; 管辖权限:{jurisdiction}; 调整类别:{adjust_type}" + (f"; {remark}" if remark else ''),
            })
        except Exception as e:
            print(f"Error processing row {row[0]}: {e}")
            continue
    
    wb.close()
    return results

# 处理所有文件
all_projects = []

# 技改表
jg_dir = base / '管制业务营销技改调整计划建议表'
for f in sorted(jg_dir.glob('*.xlsx')):
    year = parse_year(f.name)
    if year:
        projects = process_jg(f, year)
        all_projects.extend(projects)
        print(f"{f.name}: {len(projects)} 个工程类项目")

# 修理表
xl_dir = base / '管制业务营销修理调整计划建议表'
for f in sorted(xl_dir.glob('*.xlsx')):
    year = parse_year(f.name)
    if year:
        projects = process_xl(f, year)
        all_projects.extend(projects)
        print(f"{f.name}: {len(projects)} 个项目")

print(f"\n总计: {len(all_projects)} 个项目")

# 写入模板
wb = openpyxl.load_workbook(template_path)
ws = wb.active

for i, proj in enumerate(all_projects, 3):
    ws.cell(row=i, column=1, value=proj['序号'])
    ws.cell(row=i, column=2, value=proj['项目名称'])
    ws.cell(row=i, column=3, value=proj['项目类别'])
    ws.cell(row=i, column=4, value=proj['项目编号'])
    ws.cell(row=i, column=5, value=proj['立项时间'])
    ws.cell(row=i, column=6, value=proj['项目中标时间'])
    ws.cell(row=i, column=7, value=proj['项目合同金额'])
    ws.cell(row=i, column=8, value=proj['项目结算金额'])
    ws.cell(row=i, column=9, value=proj['建设单位名称'])
    ws.cell(row=i, column=10, value=proj['施工单位名称'])
    ws.cell(row=i, column=11, value=proj['项目合同编号'])
    ws.cell(row=i, column=12, value=proj['分包单位（如有）'])
    ws.cell(row=i, column=13, value=proj['分包金额（如有）'])
    ws.cell(row=i, column=14, value=proj['备注'])

wb.save(output_path)
print(f"\n输出文件: {output_path}")
print(f"共写入 {len(all_projects)} 条记录")
