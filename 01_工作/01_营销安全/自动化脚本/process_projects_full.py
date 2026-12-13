import openpyxl
from openpyxl import Workbook
from pathlib import Path
import re

base = Path('/Users/xsx/Desktop/20260827纪委需要调取2013年至2019年期间市场营销工程项目')
template_path = base / '1.工作通知/项目清单（模板).xlsx'
output_path = Path('/Users/xsx/Desktop/项目清单_营销工程类_完整版.xlsx')

# 读取模板
wb_template = openpyxl.load_workbook(template_path)
ws_template = wb_template.active

# 获取模板表头（第2行）
header_row = []
for cell in ws_template[2]:
    header_row.append(cell.value)

# 新建输出工作簿
wb_output = Workbook()
ws_output = wb_output.active
ws_output.title = '营销工程类项目清单'

# 写入表头
for col, header in enumerate(header_row, 1):
    ws_output.cell(row=1, column=col, value=header)

# 收集所有项目
all_projects = []
seq = 1

# 读取合同信息
contract_file = base / '5.提供协助的资料/东莞供电局项目信息1/东莞供电局.xlsx'
wb_contract = openpyxl.load_workbook(contract_file, data_only=True)
ws_contract = wb_contract.active

contracts = []
for row in ws_contract.iter_rows(min_row=2, values_only=True):
    if row[0] and row[13]:  # 有标包ID和项目名称
        contract_name = str(row[2]) if row[2] else ''
        project_name = str(row[13]) if row[13] else ''
        contracts.append({
            'contract_no': row[1],
            'contract_name': contract_name,
            'project_name': project_name,
            'contractor': row[5],
            'amount': row[3],
            'year': str(row[29])[:4] if row[29] else ''
        })

print(f'合同记录数: {len(contracts)}')

# 处理技改调整计划建议表
tech_dir = base / '4.报出资料/管制业务营销技改调整计划建议表'
for tech_file in sorted(tech_dir.glob('*.xlsx')):
    print(f'\n处理技改表: {tech_file.name}')
    wb = openpyxl.load_workbook(tech_file, data_only=True)
    ws = wb.active
    
    year = tech_file.stem.split('_')[-1] if '_' in tech_file.stem else ''
    
    # 找表头行
    header_row_idx = None
    for i, row in enumerate(ws.iter_rows(values_only=True), 1):
        if row[0] == '序号' and row[1] == '项目名称':
            header_row_idx = i
            break
    
    if not header_row_idx:
        continue
    
    # 处理数据行
    for row in ws.iter_rows(min_row=header_row_idx+1, values_only=True):
        if not row[0] or not str(row[0]).isdigit():
            continue
        
        proj_type = row[12] if len(row) > 12 else None
        if str(proj_type) != '工程类':
            continue
        
        proj_name = str(row[1]) if row[1] else ''
        proj_no = row[2] if len(row) > 2 else None
        
        # 匹配合同
        contractor = None
        contract_no = None
        contract_amount = None
        
        for contract in contracts:
            # 通过项目名称关键词匹配
            if contract['project_name'] and proj_name:
                # 提取关键词进行匹配
                keywords = re.findall(r'[\u4e00-\u9fa5]+', proj_name)
                for kw in keywords:
                    if len(kw) >= 3 and kw in contract['project_name']:
                        contractor = contract['contractor']
                        contract_no = contract['contract_no']
                        contract_amount = contract['amount']
                        break
                if contractor:
                    break
        
        project = {
            '序号': seq,
            '项目名称': proj_name,
            '项目类别': proj_type,
            '项目编号': proj_no,
            '立项时间': year,
            '项目中标时间': None,
            '项目合同金额': contract_amount,
            '项目结算金额': None,
            '建设单位名称': row[5] if len(row) > 5 else None,
            '施工单位名称': contractor,
            '项目合同编号': contract_no,
            '分包单位（如有）': None,
            '分包金额（如有）': None,
            '备注': f'来源:技改表_{year}'
        }
        all_projects.append(project)
        seq += 1

print(f'技改表工程类项目数: {len(all_projects)}')

# 处理修理调整计划建议表
repair_dir = base / '4.报出资料/管制业务营销修理调整计划建议表'
repair_count = 0
for repair_file in sorted(repair_dir.glob('*.xlsx')):
    print(f'\n处理修理表: {repair_file.name}')
    wb = openpyxl.load_workbook(repair_file, data_only=True)
    ws = wb.active
    
    # 从文件名提取年份
    year = ''
    for part in repair_file.stem.split('_'):
        if part.isdigit() and len(part) == 4:
            year = part
            break
    if not year:
        # 尝试从其他部分提取
        match = re.search(r'(\d{4})年', repair_file.stem)
        if match:
            year = match.group(1)
    
    # 找表头行
    header_row_idx = None
    for i, row in enumerate(ws.iter_rows(values_only=True), 1):
        if row[0] == '序号' and row[1] == '项目名称':
            header_row_idx = i
            break
    
    if not header_row_idx:
        continue
    
    # 修理表项目都是工程类
    for row in ws.iter_rows(min_row=header_row_idx+1, values_only=True):
        if not row[0] or not str(row[0]).isdigit():
            continue
        
        # 跳过汇总行
        if row[1] and ('合计' in str(row[1]) or '其中' in str(row[1])):
            continue
        
        proj_name = str(row[1]) if row[1] else ''
        proj_no = row[2] if len(row) > 2 else None
        
        # 匹配合同
        contractor = None
        contract_no = None
        contract_amount = None
        
        for contract in contracts:
            if contract['project_name'] and proj_name:
                keywords = re.findall(r'[\u4e00-\u9fa5]+', proj_name)
                for kw in keywords:
                    if len(kw) >= 3 and kw in contract['project_name']:
                        contractor = contract['contractor']
                        contract_no = contract['contract_no']
                        contract_amount = contract['amount']
                        break
                if contractor:
                    break
        
        project = {
            '序号': seq,
            '项目名称': proj_name,
            '项目类别': '工程类',
            '项目编号': proj_no,
            '立项时间': year,
            '项目中标时间': None,
            '项目合同金额': contract_amount,
            '项目结算金额': None,
            '建设单位名称': row[19] if len(row) > 19 else None,
            '施工单位名称': contractor,
            '项目合同编号': contract_no,
            '分包单位（如有）': None,
            '分包金额（如有）': None,
            '备注': f'来源:修理表_{year}'
        }
        all_projects.append(project)
        seq += 1
        repair_count += 1

print(f'修理表工程类项目数: {repair_count}')

# 写入数据
for row_idx, project in enumerate(all_projects, 2):
    for col_idx, header in enumerate(header_row, 1):
        value = project.get(header)
        ws_output.cell(row=row_idx, column=col_idx, value=value)

# 保存
wb_output.save(output_path)
print(f'\n===== 完成 =====')
print(f'输出文件: {output_path}')
print(f'总项目数: {len(all_projects)} (技改:{len(all_projects)-repair_count}, 修理:{repair_count})')
