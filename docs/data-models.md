# 데이터 모델 정의 (KIK-524)

`yahoo_client`가 반환하는 2종류의 dict 스키마입니다. 스크리너, 리포트, 헬스체크 등 모든 코어 모듈이 이 구조에 의존합니다.

---

## stock_info dict (27 필드)

`yahoo_client.get_stock_info(symbol)`이 반환하는 기본 데이터입니다. JSON 캐시 대상입니다.

| 키 | 타입 | 설명 | yfinance 원본 키 | 정규화 |
|:---|:---|:---|:---|:---|
| `symbol` | `str` | 티커 심볼 | 인자 | - |
| `name` | `str \| None` | 기업명 | `shortName` / `longName` | - |
| `sector` | `str \| None` | 섹터 | `sector` | - |
| `industry` | `str \| None` | 업종 | `industry` | - |
| `currency` | `str \| None` | 통화 코드 (JPY/USD 등) | `currency` | - |
| `price` | `float \| None` | 현재 주가 | `regularMarketPrice` | - |
| `market_cap` | `float \| None` | 시가총액 | `marketCap` | - |
| `per` | `float \| None` | PER(주가수익비율) | `trailingPE` | - |
| `forward_per` | `float \| None` | 예상 PER | `forwardPE` | - |
| `pbr` | `float \| None` | PBR(주가순자산비율) | `priceToBook` | - |
| `psr` | `float \| None` | PSR(주가매출비율) | `priceToSalesTrailing12Months` | - |
| `roe` | `float \| None` | ROE(자기자본이익률). 비율 (0.12 = 12%) | `returnOnEquity` | - |
| `roa` | `float \| None` | ROA(총자산이익률). 비율 | `returnOnAssets` | - |
| `profit_margin` | `float \| None` | 순이익률. 비율 | `profitMargins` | - |
| `operating_margin` | `float \| None` | 영업이익률. 비율 | `operatingMargins` | - |
| `dividend_yield` | `float \| None` | 배당수익률(예상). 비율 (0.028 = 2.8%) | `dividendYield` | `_normalize_ratio` |
| `dividend_yield_trailing` | `float \| None` | 배당수익률(실적). 비율 | `trailingAnnualDividendYield` | - |
| `payout_ratio` | `float \| None` | 배당성향. 비율 | `payoutRatio` | - |
| `revenue_growth` | `float \| None` | 매출 성장률. 비율 (0.15 = 15%) | `revenueGrowth` | - |
| `earnings_growth` | `float \| None` | 이익 성장률. 비율 | `earningsGrowth` | - |
| `debt_to_equity` | `float \| None` | D/E 비율(백분율, 105.0 = 105%) | `debtToEquity` | - |
| `current_ratio` | `float \| None` | 유동비율 | `currentRatio` | - |
| `free_cashflow` | `float \| None` | 잉여현금흐름(절대값) | `freeCashflow` | - |
| `beta` | `float \| None` | 베타값 | `beta` | - |
| `fifty_two_week_high` | `float \| None` | 52주 최고가 | `fiftyTwoWeekHigh` | - |
| `fifty_two_week_low` | `float \| None` | 52주 최저가 | `fiftyTwoWeekLow` | - |
| `quoteType` | `str \| None` | 종류 ("EQUITY" / "ETF" 등) | `quoteType` | - |

**합계: 27 키** (`quoteType`은 KIK-469에서 추가)

### 정규화 규칙 (`_normalize_ratio`)

yfinance는 `dividendYield`를 퍼센트 값(예: 2.52)으로 반환합니다. `_normalize_ratio()`는 항상 100으로 나누어 비율로 변환합니다.

```python
def _normalize_ratio(value):
    if value is None:
        return None
    return value / 100.0  # 2.52 -> 0.0252
```

`dividend_yield_trailing`(`trailingAnnualDividendYield`)은 yfinance가 이미 비율로 반환하므로 정규화가 불필요합니다.

### 이상치 새니타이즈 (`_sanitize_anomalies`)

| 필드 | 조건 | 처리 |
|:---|:---|:---|
| `dividend_yield` | > 0.15 (15%) | -> `None` |
| `dividend_yield_trailing` | > 0.15 (15%) | -> `None` |
| `pbr` | < 0.05 | -> `None` |
| `per` | 0 < per < 1.0 | -> `None` |
| `roe` | < -1.0 or > 2.0 | -> `None` |

### 별칭 대응

yfinance 원본 키와 정규화 키의 대응표:

| 정규화 키 | yfinance 원본 키 |
|:---|:---|
| `per` | `trailingPE` |
| `pbr` | `priceToBook` |
| `dividend_yield` | `dividendYield` |
| `roe` | `returnOnEquity` |
| `revenue_growth` | `revenueGrowth` |

---

## stock_detail dict (45+ 필드)

`yahoo_client.get_stock_detail(symbol)`이 반환하는 상세 데이터입니다. `stock_info`의 모든 필드를 포함하며, 재무제표 데이터를 추가합니다.

### stock_info에서 상속 (27 필드)

위의 `stock_info dict`의 모든 키가 그대로 포함됩니다.

### 추가 필드: 가격

| 키 | 타입 | 설명 | 소스 |
|:---|:---|:---|:---|
| `price_history` | `list[float] \| None` | 2년치 종가 리스트(시계열 순) | `ticker.history(period="2y")` |

### 추가 필드: 대차대조표

| 키 | 타입 | 설명 | 소스 |
|:---|:---|:---|:---|
| `equity_ratio` | `float \| None` | 자기자본비율(순자산/총자산) | `balance_sheet` |
| `total_assets` | `float \| None` | 총자산 | `balance_sheet` |
| `equity_history` | `list[float]` | 순자산 추이(최신 -> 과거, 최대 4기) | `balance_sheet` |

### 추가 필드: 현금흐름

| 키 | 타입 | 설명 | 소스 |
|:---|:---|:---|:---|
| `operating_cashflow` | `float \| None` | 영업 CF | `cashflow` |
| `fcf` | `float \| None` | 잉여 CF | `cashflow` |
| `dividend_paid` | `float \| None` | 배당금 지급(음수=지출) | `cashflow` (KIK-375) |
| `stock_repurchase` | `float \| None` | 자사주 매입(음수=지출) | `cashflow` (KIK-375) |
| `dividend_paid_history` | `list[float]` | 배당금 지급 추이(최신 -> 과거, 최대 4기) | `cashflow` (KIK-380) |
| `stock_repurchase_history` | `list[float]` | 자사주 매입 추이(최신 -> 과거, 최대 4기) | `cashflow` (KIK-380) |
| `cashflow_fiscal_years` | `list[int]` | 각 기의 회계연도(예: [2025, 2024, 2023]) | `cashflow` (KIK-380) |

### 추가 필드: 손익계산서

| 키 | 타입 | 설명 | 소스 |
|:---|:---|:---|:---|
| `net_income_stmt` | `float \| None` | 당기순이익 | `income_stmt` |
| `eps_current` | `float \| None` | 희석 EPS(최신 기) | `income_stmt` |
| `eps_previous` | `float \| None` | 희석 EPS(전기) | `income_stmt` |
| `eps_growth` | `float \| None` | EPS 성장률. 비율 (0.094 = 9.4%) | 산출 |
| `revenue_history` | `list[float]` | 매출 추이(최신 -> 과거, 최대 4기) | `income_stmt` |
| `net_income_history` | `list[float]` | 순이익 추이(최신 -> 과거, 최대 4기) | `income_stmt` |

### 추가 필드: 부채 및 평가

| 키 | 타입 | 설명 | 소스 |
|:---|:---|:---|:---|
| `total_debt` | `float \| None` | 이자부채 합계 | `ticker.info` |
| `ebitda` | `float \| None` | EBITDA | `ticker.info` |

### 추가 필드: 애널리스트 (KIK-359)

| 키 | 타입 | 설명 | 소스 |
|:---|:---|:---|:---|
| `target_high_price` | `float \| None` | 애널리스트 목표 주가(상한) | `ticker.info` |
| `target_low_price` | `float \| None` | 애널리스트 목표 주가(하한) | `ticker.info` |
| `target_mean_price` | `float \| None` | 애널리스트 목표 주가(평균) | `ticker.info` |
| `number_of_analyst_opinions` | `int \| None` | 애널리스트 수 | `ticker.info` |
| `recommendation_mean` | `float \| None` | 추천 평균값 (1=Strong Buy ~ 5=Strong Sell) | `ticker.info` |
| `forward_eps` | `float \| None` | 예상 EPS | `ticker.info` |

### 추가 필드: ETF (KIK-469)

ETF인 경우에만 유의미한 값을 가집니다. 개별 주식에서는 `None`이 많습니다.

| 키 | 타입 | 설명 | 소스 |
|:---|:---|:---|:---|
| `expense_ratio` | `float \| None` | 운용 보수율 | `ticker.info` (`annualReportExpenseRatio`) |
| `total_assets_fund` | `float \| None` | AUM(운용자산 잔고) | `ticker.info` (`totalAssets`) |
| `fund_category` | `str \| None` | 펀드 카테고리 | `ticker.info` (`category`) |
| `fund_family` | `str \| None` | 펀드 패밀리 | `ticker.info` (`fundFamily`) |

---

## 공통 유틸리티

### `finite_or_none(v)` (`src/data/common.py`)

Core 모듈에서 널리 사용되는 헬퍼입니다. NaN/Inf를 `None`으로 변환하여 안전하게 숫자를 가져옵니다.

```python
def finite_or_none(v):
    """Return v if finite number, else None."""
    if v is None:
        return None
    f = float(v)
    return None if (math.isnan(f) or math.isinf(f)) else f
```

### `_safe_get(info, key)` (`yahoo_client/_normalize.py`)

yfinance의 info dict에서 안전하게 값을 가져옵니다. NaN/Inf는 `None`으로 변환합니다.

---

## 테스트 픽스처

| 파일 | 내용 | 용도 |
|:---|:---|:---|
| `tests/fixtures/stock_info.json` | stock_info 상당(27 필드, Toyota 7203.T) | `conftest.py`의 `stock_info_data` 픽스처 |
| `tests/fixtures/stock_detail.json` | stock_detail 상당(stock_info + 추가 필드) | `conftest.py`의 `stock_detail_data` 픽스처 |

테스트에서는 `monkeypatch`로 `yahoo_client.get_stock_info` / `get_stock_detail`을 목(mock) 처리하여 이 JSON을 반환하도록 합니다.

---

## 한국 투자 환경 데이터 모델

### portfolio.csv (다중 통화 지원)

| 키 | 타입 | 설명 |
|:---|:---|:---|
| `symbol` | `str` | 티커 (`.KS`/`.KQ`/`.T`/`.SI` 등 접미사 포함. 미국은 접미사 없음) |
| `shares` | `int` | 보유 주수 |
| `cost_price` | `float` | 취득 단가 (해당 종목의 로컬 통화) |
| `cost_currency` | `str` | 통화 코드 (`KRW`/`USD`/`JPY`/`SGD`/`HKD`/`TWD`/`CNY` 등) |
| `purchase_date` | `str` | 매수일 (YYYY-MM-DD) |
| `memo` | `str` | 자유 메모 |

**환산**: `tools/currency.py` 의 `portfolio_value_in_base(positions, prices, base="KRW")` 로 원화 환산.

### 한국 세제 스키마 (Strategist what-if 계산)

| 항목 | 기본값 | 비고 |
|:---|:---|:---|
| 국내 주식 양도세 (일반투자자) | 0% (비과세) | 소액주주. 금투세(2025~) 시행 시 변경 |
| 국내 주식 양도세 (대주주) | 27.5% | 양도세 22% + 지방세 10% |
| 해외 주식 양도세 | 22% | 연 250만원 공제 후 적용 |
| 배당소득세 | 15.4% | 외국납부세액공제 적용 가능 |
| 증권거래세 (코스피 매도) | 0.18% | 농특세 0.15% 포함 |
| 증권거래세 (코스닥 매도) | 0.18% | 통합 세율 |
| 국내 주식 수수료 | 0.015% | 증권사·유관기관 수수료는 별도, 증권사별 상이 |
| 해외 주식 수수료 | 0.25% | 환전 스프레드 별도 |

세율·세법은 매년 개정될 수 있으므로 실제 신고 시 세무 전문가 확인 필요. 상세는 [.claude/agents/strategist/examples.yaml](../.claude/agents/strategist/examples.yaml) 의 `tax_rules` 섹션 참조.

### 매크로 지표 (한국 투자자 기본)

| 이름 | yfinance 심볼 | 분류 |
|:---|:---|:---|
| KOSPI | `^KS11` | 한국 대형주 |
| KOSDAQ | `^KQ11` | 한국 중소형·성장주 |
| USD/KRW | `KRW=X` | 환율 |
| S&P500 | `^GSPC` | 미국 대형주 |
| NASDAQ | `^IXIC` | 미국 기술주 |
| 닛케이225 | `^N225` | 일본 대형주 |
| VIX | `^VIX` | 공포 지수 |
| 미국 10년 국채 | `^TNX` | 금리 |
| USD/JPY, EUR/USD | `JPY=X`, `EURUSD=X` | 환율 |
| WTI 원유, 금 | `CL=F`, `GC=F` | 원자재 |

상세: [src/data/yahoo_client/macro.py](../src/data/yahoo_client/macro.py) 의 `MACRO_TICKERS`
