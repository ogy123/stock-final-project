import os
import shutil

# 1. 원본 공유 폴더 경로 및 내 저장 폴더 설정
source_dir = '/mnt/data/stock/2026-06-23'
target_dir = os.path.expanduser('~/securities_stock') # 내 홈 디렉터리 내 securities_stock 폴더

# 저장할 폴더가 없으면 생성
os.makedirs(target_dir, exist_ok=True)

# 2. 증권 업종 주요 종목 코드 리스트 (필요시 종목코드 추가 가능)
securities_codes = [
    '071050', # 한국금융지주
    '006800', # 미래에셋증권
    '005940', # NH투자증권
    '016360', # 삼성증권
    '039490', # 키움증권
    '003540', # 대신증권
    '001500', # 현대차증권
    '001270', # 부국증권
    '001750', # 한양증권
    '003470', # 유안타증권
    '005810', # 풍산홀딩스/증권 관련
    '030610', # 교보증권
    '001510'  # SK증권
]

copied_count = 0

# 3. 공유 폴더에서 증권 종목 파일만 찾아 내 폴더로 복사
for code in securities_codes:
    # html 또는 csv 파일 확장자 대응
    for ext in ['.html', '.csv']:
        file_name = f"{code}{ext}"
        source_file = os.path.join(source_dir, file_name)
        
        if os.path.exists(source_file):
            target_file = os.path.join(target_dir, file_name)
            shutil.copy(source_file, target_file)
            print(f"복사 완료: {file_name} -> {target_dir}")
            copied_count += 1

print(f"\n총 {copied_count}개의 증권 업종 파일이 '{target_dir}' 폴더로 복사되었습니다.")





import glob
import os
import pandas as pd

# 1. 내 증권주 폴더 경로 지정
folder_path = os.path.expanduser('~/securities_stock')
html_files = glob.glob(os.path.join(folder_path, '*.html'))

all_data = []

for file_path in html_files:
    stock_code = os.path.basename(file_path).replace('.html', '')
    try:
        # HTML 내의 모든 표(table) 데이터를 DataFrame으로 읽기
        tables = pd.read_html(file_path, encoding='utf-8')
        if tables:
            df = tables[0]  # 주데이터 표 선택
            df.insert(0, '종목코드', stock_code)  # 종목코드 칼럼 맨 앞에 추가
            all_data.append(df)
            print(f"[{stock_code}] 추출 완료")
    except Exception as e:
        print(f"[{stock_code}] 변환 오류: {e}")

# 2. 통합 후 엑셀 파일로 저장
if all_data:
    final_df = pd.concat(all_data, ignore_index=True)
    
    # 엑셀 파일(.xlsx) 및 CSV 파일로 저장
    excel_path = os.path.expanduser('~/securities_stock_data.xlsx')
    final_df.to_excel(excel_path, index=False, engine='openpyxl')
    print(f"\n🎉 성공적으로 엑셀 파일이 생성되었습니다: {excel_path}")
