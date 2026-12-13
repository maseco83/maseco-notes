import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font

# 读人员清册
df_staff = pd.read_excel('/Users/xsx/Desktop/人员清册2.xlsx', skiprows=1)
df_staff.columns = ['账号', '姓名', '单位', '分部镇街中心', '班组']

# 按姓名分组，检测冲突
name_groups = df_staff.groupby('姓名').agg({
    '单位': lambda x: list(x.unique()),
    '分部镇街中心': lambda x: list(x.unique())
}).reset_index()

conflict_map = {}
for _, row in name_groups.iterrows():
    units = row['单位']
    divisions = row['分部镇街中心']
    if len(units) > 1 or len(divisions) > 1:
        conflict_map[row['姓名']] = {
            '单位异常': '、'.join(units),
            '分部异常': '、'.join(divisions)
        }

# 去重取第一条
df_staff_unique = df_staff.drop_duplicates(subset=['姓名'], keep='first')
unit_map = dict(zip(df_staff_unique['姓名'], df_staff_unique['单位']))
division_map = dict(zip(df_staff_unique['姓名'], df_staff_unique['分部镇街中心']))

# 读合并表格（所有列当字符串）
df_merge = pd.read_excel('/Users/xsx/Desktop/合并表格.xlsx', dtype=str)
print(f'合并表格形状: {df_merge.shape}')

# 匹配
df_merge['单位'] = df_merge['操作人'].map(unit_map)
df_merge['分部镇街中心'] = df_merge['操作人'].map(division_map)
df_merge['单位异常'] = df_merge['操作人'].map(lambda x: conflict_map.get(x, {}).get('单位异常', '') if pd.notna(x) else '')
df_merge['分部异常'] = df_merge['操作人'].map(lambda x: conflict_map.get(x, {}).get('分部异常', '') if pd.notna(x) else '')

# 确保D列是字符串
df_merge['计划编号'] = df_merge['计划编号'].astype(str)

# 用openpyxl写入
wb = Workbook()
ws = wb.active
ws.title = "合并数据"

# 写入表头
headers = list(df_merge.columns)
ws.append(headers)
for cell in ws[1]:
    cell.font = Font(bold=True)

# 逐行写入数据，D列强制字符串
for idx, row in df_merge.iterrows():
    row_data = []
    for col_idx, col_name in enumerate(df_merge.columns, start=1):
        val = row[col_name]
        # D列(计划编号)强制转字符串
        if col_name == '计划编号' and val is not None:
            row_data.append(str(val))
        else:
            row_data.append(val if pd.notna(val) else '')
    ws.append(row_data)

# 设置D列(第2列)为文本格式
for row in range(2, ws.max_row + 1):
    cell = ws.cell(row=row, column=2)
    cell.number_format = '@'

# 保存
out_path = '/Users/xsx/Desktop/合并表格_匹配结果.xlsx'
wb.save(out_path)
print(f'\n✅ 已保存到: {out_path}')
