import os
import re
import pandas as pd

base_dir = '/mnt/data/stock'
date_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}$')

# 진짜 날짜 폴더만 추출 (이상한 폴더명 필터링)
all_entries = os.listdir(base_dir)
date_folders = sorted([f for f in all_entries if os.path.isdir(os.path.join(base_dir, f)) and date_pattern.match(f)])

empty_files_count = 0
total_files_checked = 0

print("=== 🚨 데이터 결함(Defect) 탐색 리포트 ===\n")

# 1. 대규모 데이터 누락(수집 공백) 구간 탐색
print("[1] 수집 공백(Data Gap) 구간 탐색 중...")
dates = pd.to_datetime(date_folders)
df_dates = pd.DataFrame({'Date': dates})
# 앞 날짜와의 일수 차이 계산
df_dates['Diff'] = df_dates['Date'].diff().dt.days

# 주말/연휴(보통 3~5일)를 감안해 10일 이상 비어있으면 큰 결함(공백)으로 간주
gaps = df_dates[df_dates['Diff'] > 10]
if not gaps.empty:
    for _, row in gaps.iterrows():
        gap_days = int(row['Diff']) - 1
        print(f" -> ⚠️ 결함 발견: {row['Date'].strftime('%Y-%m-%d')} 이전 약 {gap_days}일간 데이터 누락")
else:
    print(" -> 10일 이상의 대규모 누락 구간 없음.")

# 2. 손상된 빈 파일(0 Byte) 탐색
print("\n[2] 손상된 파일(0 Byte) 탐색 중... (240만 개 확인으로 1~2분 소요)")
for date_str in date_folders:
    folder_path = os.path.join(base_dir, date_str)
    files = os.listdir(folder_path)
    for file in files:
        total_files_checked += 1
        file_path = os.path.join(folder_path, file)
        # 파일 용량이 0 바이트인 경우 결함으로 카운트
        if os.path.getsize(file_path) == 0:
            empty_files_count += 1

print(f" -> 총 {total_files_checked:,}개 파일 중, 내용이 없는 빈 파일: {empty_files_count:,}개 발견")
print("\n=========================================")
