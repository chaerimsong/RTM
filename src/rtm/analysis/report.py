#!/usr/bin/env python3
"""
매수 기회 분석 리포트 생성기

Usage:
    conda activate liberty
    python src/rtm/analysis/report.py

Output:
    data/reports/YYYY-MM-DD/
        report.txt - 전체 요약 및 섹터별 추천
        signals.csv - 상세 데이터
"""

import pandas as pd
from pathlib import Path
from datetime import datetime
import numpy as np

# 섹터 정보
SECTORS = {
    "financial": {
        "name": "💼 금융 섹터 (Financials - XLF)",
        "symbols": ["BRK-B", "JPM", "V", "MA", "BAC"]
    },
    "technology": {
        "name": "💻 기술 섹터 (Technology - XLK)",
        "symbols": ["NVDA", "MSFT", "AAPL", "AVGO", "PLTR"]
    },
    "utilities": {
        "name": "⚡ 유틸리티 섹터 (Utilities - XLU)",
        "symbols": ["NEE", "CEG", "SO", "DUK", "VST"]
    },
    "communication": {
        "name": "📡 커뮤니케이션 섹터 (Communication Services - XLC)",
        "symbols": ["GOOGL", "META", "NFLX", "TMUS", "DIS"]
    }
}

def get_latest_metrics(base_path: str) -> pd.DataFrame:
    """최신 메트릭 데이터를 읽어옴"""
    processed_dir = Path(base_path) / 'processed' / 'daily'
    date_folders = [d for d in processed_dir.iterdir() if d.is_dir()]
    if not date_folders:
        raise FileNotFoundError("No processed data found")
    
    latest_folder = max(date_folders)
    metrics_file = latest_folder / 'metrics.csv'
    
    print(f"Reading metrics from {metrics_file}")
    return pd.read_csv(metrics_file)

def find_opportunities(df: pd.DataFrame, 
                      price_z_threshold: float = -1.5,
                      volume_z_threshold: float = 1.0,
                      return_threshold: float = -0.02) -> pd.DataFrame:
    """매수 기회 찾기"""
    latest_date = df['Date'].max()
    current = df[df['Date'] == latest_date].copy()
    
    # 조건 적용
    current['is_opportunity'] = (
        (current['Price_Z'] <= price_z_threshold) &      # 가격이 낮음
        (current['Volume_Z'] >= volume_z_threshold) &    # 거래량 많음
        (current['Return_5D'] <= return_threshold)       # 최근 하락
    )
    
    return current

def create_report(df: pd.DataFrame, opportunities: pd.DataFrame, report_path: Path):
    """리포트 생성"""
    report_lines = []
    
    # 헤더
    report_lines.append("📊 되돌림 매수 기회 리포트")
    report_lines.append(f"생성: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"데이터 기준일: {df['Date'].max()}")
    report_lines.append("\n")
    
    # 분석 방법 설명
    report_lines.append("📝 분석 방법")
    report_lines.append("1. 가격 Z스코어 (Price_Z)")
    report_lines.append("   - 현재 주가가 20일 평균에서 얼마나 벗어났는지를 표준편차로 측정")
    report_lines.append("   - -1.5 이하: 평균보다 많이 떨어져 있어 반등 가능성")
    report_lines.append("   - 값이 작을수록 더 많이 떨어진 상태")
    report_lines.append("")
    report_lines.append("2. 거래량 Z스코어 (Volume_Z)")
    report_lines.append("   - 현재 거래량이 20일 평균 대비 얼마나 많은지 측정")
    report_lines.append("   - 1.0 이상: 평소보다 거래량이 많음 = 시장의 관심도 증가")
    report_lines.append("")
    report_lines.append("3. 5일 수익률 (Return_5D)")
    report_lines.append("   - 최근 5거래일 동안의 가격 변화율")
    report_lines.append("   - -2% 이하: 최근 하락 추세 확인")
    report_lines.append("")
    report_lines.append("매수 기회 포착 조건:")
    report_lines.append("- 가격이 많이 떨어짐 (Price_Z ≤ -1.5)")
    report_lines.append("- 거래량 증가 (Volume_Z ≥ 1.0)")
    report_lines.append("- 최근 하락 확인 (Return_5D ≤ -2%)")
    report_lines.append("\n")
    
    # 전체 요약
    total_opportunities = opportunities[opportunities['is_opportunity']].shape[0]
    report_lines.append(f"📈 전체 요약")
    report_lines.append(f"- 분석 종목 수: {len(df['Symbol'].unique())}")
    report_lines.append(f"- 매수 기회 포착: {total_opportunities}종목")
    if total_opportunities > 0:
        ops = opportunities[opportunities['is_opportunity']]
        report_lines.append("- 평균 하락폭(5일): {:.1f}%".format(ops['Return_5D'].mean() * 100))
        report_lines.append("- 평균 Z스코어: {:.2f}".format(ops['Price_Z'].mean()))
    report_lines.append("\n")
    
    # 섹터별 분석
    report_lines.append("🔍 섹터별 분석")
    for sector_key, sector_info in SECTORS.items():
        sector_name = sector_info['name']
        sector_symbols = sector_info['symbols']
        
        sector_ops = opportunities[
            (opportunities['Symbol'].isin(sector_symbols)) &
            (opportunities['is_opportunity'])
        ]
        
        report_lines.append(f"\n{sector_name}")
        if len(sector_ops) > 0:
            for _, row in sector_ops.iterrows():
                report_lines.append(f"  {row['Symbol']:6}")
                report_lines.append(f"    - 현재가: ${row['Close']:,.2f} (5일 전 대비 {row['Return_5D']:,.1%})")
                report_lines.append(f"    - 가격 Z스코어: {row['Price_Z']:.2f} → {'매우 낮음' if row['Price_Z'] <= -2 else '낮음'}")
                report_lines.append(f"    - 거래량: 평소 대비 {row['Volume_Z']:.1f}σ 많음")
                ma20 = row['MA20']
                to_ma = (ma20 / row['Close'] - 1) * 100
                report_lines.append(f"    - 20일 이평선: ${ma20:.2f} (현재가에서 {to_ma:.1f}% 위)")
        else:
            report_lines.append("  매수 기회 없음")
        report_lines.append("")
    
    # 종합 의견
    report_lines.append("\n💡 종합 의견")
    if total_opportunities == 0:
        report_lines.append("현재 뚜렷한 매수 기회가 포착되지 않았습니다.")
    else:
        report_lines.append("특히 주목할 만한 종목:")
        top_ops = opportunities[opportunities['is_opportunity']].sort_values('Price_Z')
        for _, row in top_ops.head(3).iterrows():
            reason = []
            if row['Price_Z'] <= -2:
                reason.append("매우 큰 하락")
            if row['Volume_Z'] >= 2:
                reason.append("거래량 급증")
            if row['Return_5D'] <= -0.05:
                reason.append("큰 폭의 조정")
            report_lines.append(f"- {row['Symbol']}: {', '.join(reason)}")
    
    # 파일로 저장
    report_path.write_text('\n'.join(report_lines), encoding='utf-8')
    print(f"\nReport saved to {report_path}")
    
    # 콘솔에도 출력
    print("\n" + "\n".join(report_lines))

def main():
    base_path = 'data'
    
    # 데이터 읽기
    df = get_latest_metrics(base_path)
    
    # 매수 기회 찾기
    opportunities = find_opportunities(df)
    
    # 저장 경로
    today = datetime.now().strftime('%Y-%m-%d')
    report_dir = Path(base_path) / 'reports' / today
    report_dir.mkdir(parents=True, exist_ok=True)
    
    # 리포트 생성
    create_report(df, opportunities, report_dir / 'report.txt')
    
    # 상세 데이터 저장
    opportunities.to_csv(report_dir / 'signals.csv', index=False)

if __name__ == "__main__":
    main()