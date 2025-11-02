#!/usr/bin/env python3
"""
기술적 지표 계산기

Usage:
    conda activate liberty
    python src/rtm/data/calculator.py

Input:
    data/raw/daily/YYYY-MM-DD/prices.csv

Output:
    data/processed/daily/YYYY-MM-DD/metrics.csv
    컬럼:
    - Date: 날짜
    - Symbol: 종목코드
    - Close: 종가
    - MA20: 20일 이동평균
    - STD20: 20일 표준편차
    - Price_Z: (종가-MA20)/STD20
    - Volume: 거래량
    - Volume_MA20: 거래량 20일 평균
    - Volume_STD20: 거래량 20일 표준편차
    - Volume_Z: (거래량-Volume_MA20)/Volume_STD20
    - Return_5D: 5일 수익률
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

def calculate_metrics(df: pd.DataFrame, ma_period: int = 20) -> pd.DataFrame:
    """
    주가 데이터로부터 기술적 지표들을 계산
    - 개별 심볼별로 계산 후 합침
    """
    results = []
    
    # 심볼별로 계산
    for symbol in df['Symbol'].unique():
        # 해당 심볼의 데이터
        symbol_df = df[df['Symbol'] == symbol].sort_values('Date')
        
        # 이동평균/표준편차 계산
        ma20 = symbol_df['Close'].rolling(window=ma_period).mean()
        std20 = symbol_df['Close'].rolling(window=ma_period).std()
        
        # 거래량 지표
        vol_ma20 = symbol_df['Volume'].rolling(window=ma_period).mean()
        vol_std20 = symbol_df['Volume'].rolling(window=ma_period).std()
        
        # 5일 수익률: (현재가/5일전 가격 - 1)
        ret_5d = symbol_df['Close'].pct_change(periods=5)
        
        # z-score 계산
        price_z = (symbol_df['Close'] - ma20) / std20
        volume_z = (symbol_df['Volume'] - vol_ma20) / vol_std20
        
        # 결과 데이터프레임 생성
        result_df = pd.DataFrame({
            'Date': symbol_df['Date'],
            'Symbol': symbol,
            'Close': symbol_df['Close'],
            'MA20': ma20,
            'STD20': std20,
            'Price_Z': price_z,
            'Volume': symbol_df['Volume'],
            'Volume_MA20': vol_ma20,
            'Volume_STD20': vol_std20,
            'Volume_Z': volume_z,
            'Return_5D': ret_5d
        })
        
        results.append(result_df)
    
    # 모든 심볼의 결과를 합침
    return pd.concat(results, ignore_index=True)

def process_daily_data(base_path: str):
    """
    1. 최신 raw 데이터를 찾아서 읽음
    2. 지표 계산
    3. processed 폴더에 저장
    """
    # 최신 데이터 폴더 찾기
    raw_dir = Path(base_path) / 'raw' / 'daily'
    if not raw_dir.exists():
        raise FileNotFoundError(f"Raw data directory not found: {raw_dir}")
        
    # 가장 최근 날짜의 폴더 찾기
    date_folders = [d for d in raw_dir.iterdir() if d.is_dir()]
    if not date_folders:
        raise FileNotFoundError("No date folders found in raw directory")
    latest_folder = max(date_folders)
    
    # prices.csv 읽기
    prices_file = latest_folder / 'prices.csv'
    if not prices_file.exists():
        raise FileNotFoundError(f"Prices file not found: {prices_file}")
    
    print(f"Reading data from {prices_file}")
    df = pd.read_csv(prices_file)
    
    # 지표 계산
    print("Calculating metrics...")
    metrics_df = calculate_metrics(df)
    
    # 저장할 디렉토리 생성
    save_dir = Path(base_path) / 'processed' / 'daily' / latest_folder.name
    save_dir.mkdir(parents=True, exist_ok=True)
    
    # 결과 저장
    save_path = save_dir / 'metrics.csv'
    metrics_df.to_csv(save_path, index=False)
    print(f"Saved metrics to {save_path}")
    
    return metrics_df

def main():
    # 설정
    base_path = 'data'
    
    try:
        # 데이터 처리 및 지표 계산
        df = process_daily_data(base_path)
        
        # 간단한 통계 출력
        print("\nMetrics Summary:")
        print(f"Total rows: {len(df)}")
        print(f"Symbols: {df['Symbol'].nunique()}")
        print(f"Date range: {df['Date'].min()} to {df['Date'].max()}")
        
        # z-score 분포 확인
        print("\nZ-score distribution (current):")
        current = df[df['Date'] == df['Date'].max()]
        print("\nPrice Z-scores:")
        print(current['Price_Z'].describe())
        print("\nVolume Z-scores:")
        print(current['Volume_Z'].describe())
        
    except Exception as e:
        print(f"Error processing data: {e}")

if __name__ == "__main__":
    main()