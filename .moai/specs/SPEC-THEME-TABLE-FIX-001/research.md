# SPEC-THEME-TABLE-FIX-001 — 조사 기록 (research.md)

카드 t14(3일 등락률이 항상 0.00%)와 t15(대표종목 칸이 항상 비어 있음)를 묶은 SPEC의 근거 자료다. 모든 관측은 2026-12-02에 읽기 전용으로 직접 실행했다. 테마 캐시·운영 DB에는 쓰지 않았고, 개발 서버(launch-dev.sh·uvicorn·vite)도 띄우지 않았다.

## 1. 재현 — 네이버 모바일 목록 응답 (실제 호출 3회)

호출은 `backend/services/naver_theme_v2/crawler.py`와 같은 헤더(모바일 UA, Referer, Accept)로 했고, 호출 사이에 1초 이상 간격을 두었다.

| # | 요청 | 상태 | 결과 |
|---|---|---|---|
| 1 | `GET https://m.stock.naver.com/front-api/stock/sectors/all?sectorType=theme&businessDayCategory=daily&sectorSortType=CHANGE_RATE&nationType=domestic&pageSize=3` | 200 `application/json` | 테마 3개, `hasNext=true`, `cursor="NTM3LDcuNjE"` |
| 2 | 같은 요청, `businessDayCategory=weekly` | 200 | 테마 3개, `changeRate`가 일간과 다른 값(초전도체 35.3) |
| 3 | `GET .../front-api/domestic/sector/item/list?sectorType=theme&sectorCode=213&sectorSortType=CHANGE_RATE&page=1&pageSize=2` | 200 | `result` 키: `sectorInfo`, `items`, `hasNext` |

### 1.1 목록 응답의 테마 객체 필드 (요청 1, 전체 키 집합)

`changeRate`, `code`, `fallingCount`, `name`, `risingCount`, `topItems`, `unchangedCount` — 7개가 전부다.

- **3일 등락률 필드는 없다.** `change_pct_3d`에 대응하는 키가 테마 객체에 하나도 없다. (확인 범위: 요청 1·2의 테마 3개씩. 전체 264개 테마를 훑지는 않았다.)
- **`topItems`는 있다.** 테마마다 종목 3개이고 각 항목은 `code`·`name`·`itemLogoUrl`뿐이다. 등락률·현재가 같은 값은 없다.

응답 예시(요청 1, 값 일부):

```json
{"code":"213","name":"해저터널(지하화/지하도로 등)","changeRate":10.13,
 "risingCount":6,"unchangedCount":1,"fallingCount":2,
 "topItems":[{"code":"017510","name":"세명전기"},{"code":"025550","name":"한국선재"},{"code":"006260","name":"LS"}]}
{"code":"178","name":"전선","changeRate":9.14,"topItems":[{"code":"006340","name":"대원전선"},{"code":"024840","name":"KBI메탈"},{"code":"006260","name":"LS"}]}
{"code":"537","name":"초전도체","changeRate":7.61,"topItems":[{"code":"250060","name":"모비스"},{"code":"294630","name":"서남"},{"code":"042370","name":"비츠로테크"}]}
```

### 1.2 상세 응답 (요청 3)

종목 항목 키에 `itemCode`, `name`, `fluctuationsRatio`(문자열), `accumulatedTradingVolume`, `accumulatedTradingValue`, `marketValue`, `description` 등이 있다. 종목별 3일 등락률 필드는 없다. 테마 이름·설명은 `result.sectorInfo`에 있다.

### 1.3 `businessDayCategory` 값

`daily`·`weekly` 두 값이 200으로 응답함을 확인했다. `weekly`의 `changeRate`가 정확히 며칠 구간인지(5거래일인지 달력 7일인지)는 **확인하지 못했다**. 3일이 아니므로 3일 등락률의 대체값으로는 쓸 수 없다. 다른 값(`monthly` 등)은 호출하지 않았다.

## 2. 코드 관측

- `backend/services/naver_theme_v2/parser.py:34-35` — `parse_theme_list`가 `"change_pct_3d": 0.0`을 채운다(주석: "모바일 API 미제공 → 0.0 기본값").
- `backend/services/naver_theme_v2/parser.py:12-37` — `topItems`는 읽지 않는다. `top_stocks_preview` 키는 V2 어디서도 만들지 않는다(V1 `backend/services/naver_theme/parser.py:75`만 HTML 셀에서 만든다).
- `backend/services/naver_theme/analyzer.py:21-23` — `momentum_score = change_pct*0.6 + change_pct_3d*0.4`(가중치는 `backend/services/naver_theme/config.py:15-16`). 3일 값이 항상 0.0이므로 **모멘텀점수는 1일 등락률의 0.6배일 뿐이고, 3일 정보가 전혀 들어 있지 않다.** t14의 영향 범위는 열 하나가 아니라 모멘텀점수 열까지다.
- `backend/services/naver_theme_v2/service.py:73` — `build_strong_themes`는 상세 호출 전에 `themes_df`로 상위 N(기본 20)을 정한다. 상세 호출(`fetch_theme_detail`)은 상위 N 테마에만 한다.
- `backend/services/naver_theme_v2/service.py:191` — 빈 결과의 `change_pct_3d` 열 정의.
- `backend/routers/themes.py:10-12` — `_records`는 `df.to_dict(orient="records")`다. `NaN`이 들어가면 JSON 직렬화 문제가 생길 수 있으므로 결측을 `None`으로 내보내는 방법을 설계에서 정해야 한다(**이 경로는 직접 실행해 보지 않았다**).
- `frontend/src/api/themes.ts:9-14` — `change_pct_3d: number`(필수), `top_stocks_preview?: string`(선택).
- `frontend/src/components/ThemeAnalysis/ThemeRankingTable.tsx:19-22,78-96` — 열 정의, 3일 셀은 `getChangePctColor(theme.change_pct_3d)` 배경 + `MetricCell`. 대표종목 셀은 `theme.top_stocks_preview ?? MISSING_TEXT`. `MetricCell`은 결측을 "–"(en dash)로 그린다(SPEC-THEME-DISPLAY-UNIFY-001, AC-TDU-001·006).
- `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx:68` — 열 정렬 `case 'change_pct_3d'`.
- `ThemeAnalysis.tsx:5,20,24,34,46` — localStorage 캐시 `theme-analysis-cache-{mode}`, `cache_version` 일치 시에만 사용(REQ-NT3-015). 수동 갱신(🔄) 모델(REQ-NT3-016)이다. **이 설계는 바꾸지 않는다.** 다만 응답 형태가 바뀌면 옛 캐시가 새 화면에 섞일 수 있으므로 SPEC이 이 점을 다룬다 → plan.md의 [NEEDS CLARIFICATION].

## 3. 증거 — 10월 관찰이 지금도 같은가

출처: `/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/state/verify/8c9ed526/f7-cells.json`(2026-10-16).

- 헤더: `테마명 / 등락률 ▼ / 3일등락률 / 모멘텀점수 / 상승비율 / 대표종목`, 20행.
- **20행 모두** 3일등락률 `0.00%`, 대표종목 `–`. 모멘텀점수는 등락률의 0.6배(예: 등락률 +9.08% → 5.45, +7.24% → 4.34).

2026-12-02의 코드(parser.py:35의 0.0 고정, `topItems` 미사용)와 라이브 응답(§1.1: 3일 필드 없음, `topItems` 있음)이 10월 관찰의 원인과 일치한다. 즉 두 카드 모두 지금도 유효하다.

## 4. 3일 등락률의 다른 출처 (후보 검토)

| 후보 | 가능 여부 | 근거·한계 |
|---|---|---|
| (A) 값 없음 = 결측("–") | 가능, 비용 최소 | 프론트는 이미 `MetricCell`이 "–"를 그린다. 모멘텀점수도 결측으로 만들어야 한다(§2). 정렬·색 배경 처리 필요 |
| (B) 열 숨기기 | 가능 | 열 정의에서 제거. 모멘텀점수 열의 의미도 함께 정해야 한다 |
| (C) 소속 종목 일봉으로 계산 | **원천은 있음, 설계 필요** | 운영 일봉 DB `Output/stock_data_daily.db` 테이블 `stock_prices`(열: `Name, Date, Close, Change, ...`)에 종목별 종가가 있다. 읽기 전용 확인: 2026-12-01 기준 마지막 4거래일 `2026-12-01/11-30/11-27/11-26`, 세명전기 종가 4940→5660(11-26→12-01). 테마 3일 등락률을 `소속 종목 3거래일 수익률의 평균(또는 시가총액 가중)`으로 정의할 수 있다 |
| (D) `weekly` 목록의 `changeRate` | 부적합 | 기간이 3일이 아니고 정확한 구간도 미확인(§1.3) |

(C)의 한계와 확인하지 못한 것:

1. 일봉 DB는 종목 **이름(`Name`)** 으로 키가 잡혀 있고, 네이버 응답은 종목 **코드**·이름을 준다. 코드↔이름 매핑이 일봉 DB 쪽에 있는지, 이름 불일치(예: 모비스 vs 상호 변경)가 얼마나 되는지는 **측정하지 않았다**.
2. 일봉 DB의 최신 거래일(2026-12-01)이 라이브 응답의 당일보다 늦거나 이르면 "3일"의 기준일이 어긋난다. 라이브 응답 당일 등락률과 일봉 DB의 `Change`가 같은 날 값인지는 **확인하지 못했다**(세명전기 현재가가 일봉 DB 12-01 종가 5660이 아닌 6450으로 나왔다 — 실행 시각이 일봉 갱신 이후임을 시사한다).
3. 소속 종목은 상세 호출로 얻는데, 상세 호출은 상위 N(20) 테마에만 일어난다(§2). 3일 등락률을 계산해도 상위 N 밖 테마는 값이 없다. 상위 N을 정하는 `momentum_score`가 3일 값에 의존하면 순환이 생기므로, 상위 N 선정 기준은 1일 등락률로 유지해야 한다.
4. 상세 응답은 `pageSize=50` 한 페이지만 받는다(`crawler.py`). 50종목을 넘는 테마는 일부만 평균에 들어간다.

## 5. 대표종목(t15) 매핑 후보

| 항목 | 내용 |
|---|---|
| 원천 | 목록 응답 `topItems`(종목 3개: `code`, `name`) — 추가 호출 없이 이미 받는 응답에 들어 있다 |
| 현재 쓰임 | 없음. 파서가 읽지 않는다 |
| 프론트 현재 타입 | `top_stocks_preview?: string` — 문자열 한 칸 |
| 결정 필요 | 몇 개를 보일지(1~3), 형식(이름만 `A, B, C` / 이름+등락률 / 칩) — `topItems`에는 등락률이 없어 등락률을 보이려면 상세 응답이나 일봉 DB가 필요하다 |
| 순서 의미 | `topItems`의 정렬 기준은 **확인하지 못했다**(요청 1에서 등락률 순이 아님을 판단할 값이 없다). "대표"의 의미를 네이버 순서로 위임한다는 전제가 필요하다 |

## 6. 이번 조사에서 확인하지 못한 것

- 264개 테마 전체에서 `topItems`가 항상 3개인지(0~2개인 테마의 존재 여부).
- `topItems` 종목이 상세 응답의 종목과 같은지(보이는 대표종목과 상세 패널의 종목 일치).
- 코드↔일봉 이름 매핑 누락률(§4-1).
- `sectorSortType`의 다른 값이 3일 정렬을 제공하는지(호출하지 않았다).
- 라이브 서버에서 `NaN`이 JSON 직렬화를 깨는지(서버를 띄우지 않았다).
