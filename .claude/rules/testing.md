---
paths:
  - "tests/**/*.py"
  - "tests/conftest.py"
  - "tests/fixtures/**"
---

# 테스트 개발 규칙

## 테스트 실행

```bash
python3 -m pytest tests/ -q                        # 전체 실행 (약 979 테스트, ~4초)
python3 -m pytest tests/core/test_ticker_utils.py -v # 특정 모듈
python3 -m pytest tests/ -k "test_note"             # 키워드 지정
```

## 테스트 구조

- `tests/core/` — 코어 로직 유닛 테스트 (ticker_utils 등)
- `tests/data/` — 데이터 취득 계층 테스트 (yahoo_client, grok_client, graph_store, note_manager 등)
- `tests/conftest.py` — 공통 픽스처
- `tests/fixtures/` — JSON/CSV 테스트 데이터 (Toyota 7203.T 기반)

## 모킹 방법

- `mock_yahoo_client` 픽스처: monkeypatch로 yahoo_client 모듈 함수를 모킹
- `return_value` 를 설정해서 사용
- yahoo_client는 클래스가 아닌 모듈 함수라서 monkeypatch가 쉽다

## 테스트 작성 시 주의사항

- 각 테스트는 독립적으로 실행 가능할 것 (외부 API 의존 없음)
- yahoo_client 호출은 반드시 모킹한다
- 테스트 데이터는 `tests/fixtures/` 의 기존 데이터를 재사용
- 새 모듈에는 대응하는 테스트 파일을 작성
