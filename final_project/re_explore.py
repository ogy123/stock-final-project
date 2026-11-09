import os
import re
import pandas as pd
import matplotlib.pyplot as plt

base_dir = '/mnt/data/stock'

# YYYY-MM-DD 형식의 폴더만 정확하게 추출
date_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}$')
all_entries = os.listdir(base_dir)
date_folders = sorted([f for f in all_entries if os.path.isdir(os.path.join(base_dir, f)) and date_pattern.match(f)])

summary_list = []
print(f"총 {len(date_folders)}개의 진짜 날짜 폴더 탐색 시작...\n")

for date_str in date_folders:
    folder_path = os.path.join(base_dir, date_str)
    # 폴더 내부 전체 파일 개수 집계 (.html, .csv 등 모든 포맷)
    file_count = len(os.listdir(folder_path))
    summary_list.append({
        'Date': date_str,
        'Valid_Files': file_count
    })

df_summary = pd.DataFrame(summary_list)
df_summary['Date_dt'] = pd.to_datetime(df_summary['Date'])

# 정확한 CSV 갱신 저장
df_summary[['Date', 'Valid_Files']].to_csv('full_data_summary.csv', index=False, encoding='utf-8-sig')
print("정확한 'full_data_summary.csv' 저장 완료!")

# 2024년 7월 수집 현황 출력
july_2024 = df_summary[(df_summary['Date_dt'] >= '2024-07-01') & (df_summary['Date_dt'] <= '2024-07-31')]
print("\n=== [2024년 7월 보정된 수집 현황] ===")
print(f"• 2024년 7월 수집 일수: {len(july_2024)}일")
print(f"• 2024년 7월 일평균 수집 파일 수: {july_2024['Valid_Files'].mean():.1f}개")
print("====================================")

# 월별 시각화 그래프 갱신
df_summary['YearMonth'] = df_summary['Date_dt'].dt.to_period('M').astype(str)
df_monthly = df_summary.groupby('YearMonth')['Valid_Files'].mean().reset_index()

plt.figure(figsize=(13, 6))
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Malgun Gothic', 'AppleGothic', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False

plt.plot(df_monthly['YearMonth'], df_monthly['Valid_Files'], marker='o', linewidth=2.5, color='#1f77b4')
plt.title('Monthly Average Collected Stock Count (Corrected 2.5 Years)', fontsize=15, fontweight='bold', pad=15)
plt.xlabel('Year-Month (월별)', fontsize=12, labelpad=10)
plt.ylabel('Average Collected Stock Count (월평균 수집 수)', fontsize=12)
plt.xticks(rotation=45)
plt.grid(True, linestyle='--', alpha=0.5)
plt.tight_layout()

plt.savefig('1week_monthly_data_coverage.png', dpi=300)
print("1주차 제출용 월별 그래프 저장 완료: '1week_monthly_data_coverage.png'")
