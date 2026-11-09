import os
import glob
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# 한글 폰트 설정 (서버 환경에 따라 기본 폰트 사용)
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Malgun Gothic', 'AppleGothic', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False

# 1. 공유 데이터 전체 경로
base_dir = '/mnt/data/stock'

# 날짜별 폴더 목록 가져오기 (날짜 형식 폴더만 정렬)
date_folders = sorted([f for f in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, f))])

summary_list = []

print(f" 총 {len(date_folders)}개 날짜 폴더 탐색 시작...\n")

# 2. 날짜 폴더 전체 순회
for date_str in date_folders:
    folder_path = os.path.join(base_dir, date_str)
    
    # 해당 날짜 폴더 안의 모든 html/csv 파일 찾기
    html_files = glob.glob(os.path.join(folder_path, '*.html'))
    csv_files = glob.glob(os.path.join(folder_path, '*.csv'))
    all_files = html_files if html_files else csv_files
    
    total_files = len(all_files)
    valid_count = 0
    error_count = 0
    
    # 날짜별 데이터 파일 검증 (샘플 파싱 또는 용량 체크)
    for file_path in all_files:
        try:
            # 파일 용량이 너무 적거나(0 byte) 읽기 실패하는 경우 에러 처리
            if os.path.getsize(file_path) > 100:  
                valid_count += 1
            else:
                error_count += 1
        except Exception:
            error_count += 1

    summary_list.append({
        'Date': date_str,
        'Total_Stocks': total_files,
        'Valid_Files': valid_count,
        'Error_Files': error_count
    })

# 3. 집계 결과를 DataFrame으로 변환
df_summary = pd.DataFrame(summary_list)

# 요약 결과 터미널 출력
print("=== [전체 데이터 탐색 요약 결과] ===")
print(f"• 전체 수집 일수 (날짜 폴더 수): {len(df_summary)}일")
print(f"• 하루 평균 수집 종목 수: {df_summary['Total_Stocks'].mean():.1f}개")
print(f"• 전체 총 수집 데이터 파일 수: {df_summary['Total_Stocks'].sum():,}개")
print(f"• 읽기 실패/결측 파일 수: {df_summary['Error_Files'].sum():,}개")
print("=====================================\n")

# CSV 파일로 탐색 요약표 저장
df_summary.to_csv('full_data_summary.csv', index=False, encoding='utf-8-sig')
print(" 'full_data_summary.csv' 저장 완료.")

# 4. 1주차 면담 제출용 시각화 그래프 생성
fig, ax1 = plt.subplots(figsize=(12, 6))

# 날짜별 정상 수집 종목 수 추이 (선 그래프)
color = 'tab:blue'
ax1.set_xlabel('Date', fontsize=12, labelpad=10)
ax1.set_ylabel('Collected Stocks Count', color=color, fontsize=12)
ax1.plot(df_summary['Date'], df_summary['Valid_Files'], color=color, linewidth=2, label='Valid Stocks')
ax1.tick_params(axis='y', labelcolor=color)

# 날짜 축 간소화 (데이터가 많을 경우 일부만 표시)
tick_spacing = max(1, len(df_summary) // 10)
ax1.set_xticks(range(0, len(df_summary), tick_spacing))
ax1.set_xticklabels(df_summary['Date'].iloc[::tick_spacing], rotation=45)

# 제목 및 레이아웃 정리
plt.title('Archive Data Range & Stock Count Distribution (2.5 Years)', fontsize=14, fontweight='bold', pad=15)
plt.grid(True, linestyle='--', alpha=0.5)
plt.tight_layout()

# 그래프 파일 저장
output_plot = '1week_data_coverage.png'
plt.savefig(output_plot, dpi=300)
print(f" 1주차 면담용 그래프 저장 완료: '{output_plot}'")
