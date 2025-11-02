#!/usr/bin/env python3
"""
주가 데이터 수집기

Usage:
    conda activate liberty
    python src/rtm/data/collector.py

Output:
    data/
        raw/
            daily/
                YYYY-MM-DD/
                    prices.csv  # 전체 종목 OHLCV
            metadata/
                last_update.txt  # 마지막 업데이트 시간
"""

import yfinance as yf
import pandas as pd
from datetime import datetime
import os
from pathlib import Path

def fetch_daily_prices(symbols: list, period="2y", interval="1d") -> pd.DataFrame:
    """
    여러 종목의 가격 데이터를 가져와서 하나의 DataFrame으로 합침
    
    Returns:
        DataFrame with columns:
        - Date: 날짜
        - Symbol: 종목 코드
        - Open: 시가
        - High: 고가
        - Low: 저가
        - Close: 종가
        - Volume: 거래량
        - Dividends: 배당
        - Stock Splits: 주식분할
    """
    all_data = []
    
    for symbol in symbols:
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period, interval=interval)
            if df.empty:
                print(f"No data for {symbol}")
                continue
                
            # 심볼 정보 추가
            df = df.reset_index()  # Date를 컬럼으로
            df['Symbol'] = symbol
            all_data.append(df)
            
        except Exception as e:
            print(f"Error fetching {symbol}: {e}")
    
    if not all_data:
        return pd.DataFrame()
    
    # 전체 데이터 합치기
    result = pd.concat(all_data, ignore_index=True)
    
    # 컬럼 순서 정리
    cols = ['Date', 'Symbol', 'Open', 'High', 'Low', 'Close', 'Volume', 'Dividends', 'Stock Splits']
    return result[cols]

def save_daily_data(df: pd.DataFrame, base_path: str):
    """
    수집한 데이터를 저장
    - data/raw/daily/YYYY-MM-DD/prices.csv
    - data/raw/metadata/last_update.txt
    """
    today = datetime.now().strftime('%Y-%m-%d')
    save_dir = Path(base_path) / 'raw' / 'daily' / today
    meta_dir = Path(base_path) / 'raw' / 'metadata'
    
    # 디렉토리 생성
    save_dir.mkdir(parents=True, exist_ok=True)
    meta_dir.mkdir(parents=True, exist_ok=True)
    
    # 데이터 저장
    save_path = save_dir / 'prices.csv'
    df.to_csv(save_path, index=False)
    print(f"Saved data to {save_path}")
    
    # 마지막 업데이트 시간 기록
    update_path = meta_dir / 'last_update.txt'
    with open(update_path, 'w') as f:
        f.write(datetime.now().isoformat())
    print(f"Updated timestamp in {update_path}")

def main():
    # 설정
    base_path = "data"
    symbols = [
        "BRK-B", "JPM", "V", "MA", "BAC",          # 금융
        "NVDA", "MSFT", "AAPL", "AVGO", "PLTR",    # 기술
        "NEE", "CEG", "SO", "DUK", "VST",          # 유틸리티
        "GOOGL", "META", "NFLX", "TMUS", "DIS"     # 커뮤니케이션
    ]
    
    # 데이터 수집
    print(f"Fetching data for {len(symbols)} symbols...")
    df = fetch_daily_prices(symbols)
    
    # 결과 확인 및 저장
    if not df.empty:
        n_symbols = df['Symbol'].nunique()
        n_dates = df['Date'].nunique()
        print(f"\nCollected {n_dates} days of data for {n_symbols} symbols")
        print(f"Date range: {df['Date'].min()} to {df['Date'].max()}")
        
        # 데이터 저장
        save_daily_data(df, base_path)
    else:
        print("No data collected")

if __name__ == "__main__":
    main()