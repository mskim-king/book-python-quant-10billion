"""11-1. 공개 데이터 수집 — 한국은행 ECOS·지정학 위험(GPR) 월간 자료를 받아 CSV로 저장

실행하면 code/data/public_monthly.csv 를 새로 만듭니다(인터넷 필요).
책의 11장 예제(26~28번)는 이 CSV만 읽으므로 인터넷 없이도 실행됩니다.

ECOS 인증키: 환경변수 ECOS_API_KEY 에 본인 키를 넣으세요(ecos.bok.or.kr 에서 무료 발급).
키가 없으면 ECOS가 시험용으로 공개한 'sample' 키를 쓰며, 이 키는 한 번에 10줄만 돌려주므로 느립니다.
GPR 엑셀을 읽으려면 xlrd 가 필요합니다(pip install xlrd).
"""
import io
import json
import os
import time
import urllib.request
from datetime import date

import pandas as pd

KEY = os.environ.get("ECOS_API_KEY", "sample")
STEP = 10 if KEY == "sample" else 1000
START, END = "200901", "202610"
SERIES = {   # 이름: (통계표 코드, 항목 코드1, 항목 코드2)
    "KOSPI": ("901Y014", "1070000", ""),     # 1.5.1.2 주식시장(월,년) KOSPI_종가
    "미국주가": ("902Y002", "USA", ""),       # 9.1.6.2 국제 주요국 주가지수 · 미국
    "WTI": ("902Y003", "010101", ""),         # 9.1.6.3 국제상품가격 · 원유-WTI
    "원달러": ("731Y004", "0000001", "0000200"),  # 3.1.2.1 주요국 통화의 대원화환율 · 원/미국달러(매매기준율) · 말일자료
    "소비자심리": ("511Y002", "FME", "99988"),  # 6.2.1 소비자동향조사 · 소비자심리지수 · 전체
}


def get_json(url, tries=4):
    """연결이 끊기면 2·4·8초 기다렸다가 다시 시도합니다."""
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except OSError:
            if k == tries - 1:
                raise
            time.sleep(2 ** (k + 1))


def ecos(stat, item1, item2):
    rows, start = [], 1
    while True:
        url = (f"https://ecos.bok.or.kr/api/StatisticSearch/{KEY}/json/kr/{start}/{start + STEP - 1}/"
               f"{stat}/M/{START}/{END}/{item1}/{item2}").rstrip("/")
        body = get_json(url)
        part = body.get("StatisticSearch", {})
        rows += part.get("row", [])
        if not part or start + STEP - 1 >= part["list_total_count"]:
            break
        start += STEP
        time.sleep(0.5)
    s = pd.Series({pd.Period(x["TIME"], "M"): float(x["DATA_VALUE"]) for x in rows})
    item = " · ".join(x for x in [rows[0]["ITEM_NAME1"], rows[0].get("ITEM_NAME2")] if x)
    return s, rows[0]["STAT_NAME"], item, rows[0].get("UNIT_NAME")


cols, meta = {}, []
for name, (stat, i1, i2) in SERIES.items():
    s, stat_name, item_name, unit = ecos(stat, i1, i2)
    cols[name] = s
    meta.append(f"{name}: ECOS {stat} {stat_name} / {item_name} ({unit}) {s.index.min()}~{s.index.max()}")

req = urllib.request.Request("https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls",
                             headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=60) as r:
    gpr = pd.read_excel(io.BytesIO(r.read()))
g = gpr.set_index(pd.PeriodIndex(pd.to_datetime(gpr["month"]), freq="M"))["GPRC_KOR"].dropna()
cols["지정학위험_한국"] = g.loc[pd.Period(START, "M"):pd.Period(END, "M")]
meta.append(f"지정학위험_한국: GPR 국가별 지수 GPRC_KOR (Caldara & Iacoviello) {g.index.min()}~{g.index.max()}")

df = pd.DataFrame(cols)
df.index.name = "월"
os.makedirs("data", exist_ok=True)
df.to_csv("data/public_monthly.csv", encoding="utf-8-sig")
with open("data/public_monthly_source.txt", "w", encoding="utf-8") as f:
    f.write(f"내려받은 날: {date.today()}\n" + "\n".join(meta) + "\n")
print(f"저장: data/public_monthly.csv ({len(df)}개월 × {df.shape[1]}개 지표)")
print("\n".join(meta))
print(df.tail(3).round(2).to_string())
