import pandas as pd
import os
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows

folder = '/Users/xsx/Desktop/20260825查看埋点明细弹窗'
files = sorted([f for f in os.listdir(folder) if f.endswith('.xlsx')])
print(f'共 {len(files)} 个文件')

# 将所有列读为字符串
all_data = []
for f in files:
    try:
        df = pd.read_excel(os.path.join(folder, f), dtype=str)
        all_data.append(df)
    except Exception as e:
        print(f"读取 {f} 出错: {e}")

if all_data:
    merged = pd.concat(all_data, ignore_index=True)
    print(f'\n合并后总行数: {len(merged)}')
    
    # 用openpyxl写入，指定D列(计划编号，第2列)为文本格式
    from openpyxl import Workbook
    from openpyxl.styles import Alignment
    
    wb = Workbook()
    ws = wb.active
    ws.title = "合并数据"
    
    # 写入表头
    headers = list(merged.columns)
    ws.append(headers)
    
    # 设置表头样式（加粗）
    from openpyxl.styles import Font
    for cell in ws[1]:
        cell.font = Font(bold=True)
    
    # 写入数据，D列(计划编号)强制为文本
    for idx, row in merged.iterrows():
        data = list(row)
        ws.append(data)
    
    # 设置D列(第2列)为文本格式
    from openpyxl.styles import numbers
    for row in range(2, ws.max_row + 1):
        cell = ws.cell(row=row, column=2)  # D列是第2列(B列)
        cell.number_format = '@'  # 文本格式
    
    # 保存
    out_path = '/Users/xsx/Desktop/合并表格.xlsx'
    wb.save(out_path)
    print(f'\n已保存到: {out_path}')
