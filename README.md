# admoniter — 네이버 밴드 광고 수집 도구

네이버 밴드 홈 페이지에서 노출되는 광고를 자동 수집·집계·병합하는 파이프라인입니다.

---

## 파일 구성

| 파일 | 역할 |
|---|---|
| `ad_collector.py` | 광고 수집 (1단계) |
| `url_counter.py` | URL별 집계 (2단계) |
| `merge_ad_logs.py` | 집계 결과 병합 (3단계) |
| `prompt.md` | `ad_collector.py` 초기 생성에 사용한 프롬프트 |

---

## 실행 흐름

```
ad_collector.py  →  ad_log_*.csv
                          ↓
               url_counter.py  →  a_ad_log_*.csv
                                        ↓
                           merge_ad_logs.py  →  merged_*.csv
```

---

## 각 스크립트 상세

### 1. `ad_collector.py` — 광고 수집

Playwright로 Chrome을 실행해 네이버 밴드 홈을 300회 새로고침하며 광고 텍스트와 링크를 수집합니다.

- **브라우저**: `headless=False`, 로그인 상태 유지(`chrome_profile/` 디렉토리에 프로필 저장)
- **수집 주기**: 새로고침마다 5~9초 랜덤 대기 → 페이지 로딩 후 1초 추가 대기
- **수집 항목**: `timestamp`, `ad_title`, `ad_link`
- **출력 파일**: `ad_log_YYYYMMDD_HHMMSS.csv` (append 방식, 광고 없으면 skip)
- **설정 변수**:
  - `AD_SELECTOR` / `LINK_SELECTOR` — 광고 요소 CSS selector
  - `TOTAL_ROUNDS` — 반복 횟수 (기본 300)

```bash
python ad_collector.py
```

---

### 2. `url_counter.py` — URL별 등장 횟수 집계

`ad_collector.py`가 생성한 CSV에서 `ad_link`를 읽어 URL별 노출 횟수를 집계합니다.

- 상대 경로 URL에 `https://www.band.us` 접두어 자동 추가
- 동일 URL에 등장한 광고 멘트(`ad_title`)를 중복 제거 후 `|` 구분자로 합산
- 노출 횟수 내림차순 정렬
- **출력 파일**: 원본 파일명 앞에 `a_` 추가 (예: `a_ad_log_20260417_190003.csv`)
  - 컬럼: `count`, `ad_link`, `ad_titles`

```bash
# CSV_FILE 변수를 원하는 파일로 수정 후 실행
python url_counter.py
```

---

### 3. `merge_ad_logs.py` — 집계 결과 병합

여러 시간대의 `a_ad_log_*.csv` 파일을 `ad_link` 기준으로 outer join하여 하나의 파일로 합칩니다.

- 기준 파일(`BASE_FILE`)의 행 순서를 유지하고, 신규 URL은 뒤에 추가
- 각 파일의 집계(`count`)는 시간대별 컬럼으로 분리 (예: `2026-04-17_19:00:03`)
- `ad_titles`는 전체 파일에서 중복 제거 후 `|`로 합산
- 이미 병합된 파일을 기준 파일로 사용해 반복 병합 가능
- **출력 파일**: `merged_<기준파일명>.csv`

```bash
# 방법 1: 스크립트 내 BASE_FILE / EXTRA_FILES 변수 수정 후 실행
python merge_ad_logs.py

# 방법 2: 커맨드라인 인자 사용
python merge_ad_logs.py <기준파일> <추가파일1> [추가파일2 ...]
```

---

## 데이터 파일

| 패턴 | 생성 스크립트 | 내용 |
|---|---|---|
| `ad_log_*.csv` | `ad_collector.py` | 원시 수집 로그 (timestamp / ad_title / ad_link) |
| `a_ad_log_*.csv` | `url_counter.py` | URL별 집계 (count / ad_link / ad_titles) |
| `merged_*.csv` | `merge_ad_logs.py` | 시간대별 병합 결과 |

---

## 의존성

```bash
pip install playwright pandas
playwright install chromium
```
