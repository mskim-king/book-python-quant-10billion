"""10-1. 외부 데이터 정렬 — '같은 달'로 붙이면 예측력이 있어 보이는 함정 (가상 데이터)

월말에 알 수 있는 지표(t월)는 다음 달(t+1월) 수익률 예측에만 쓸 수 있습니다.
같은 달 수익률과 붙이면 '설명'일 뿐 '예측'이 아닙니다.
"""
import pandas as pd
from sample_data import make_alt_data

rets, stock, macro, sens = make_alt_data()
mkt = macro["시장수익률"]
print("월별 시장 지표 (앞 3개월)")
print(macro.drop(columns="시장수익률").head(3).to_string())


def available(series: pd.Series, lag_months: int) -> pd.Series:
    """발표 지연을 반영해 '그 시점에 실제로 알 수 있던 값'으로 미룹니다."""
    return series.shift(lag_months)


rows = []
for col in ["해외지수", "원자재", "예탁금증가율", "심리지수", "정세위험"]:
    same = macro[col].corr(mkt)                       # 잘못된 정렬: t월 지표 ↔ t월 수익률
    nxt = available(macro[col], 1).corr(mkt)          # 올바른 정렬: t월 지표 ↔ t+1월 수익률
    rows.append({"지표": col, "같은 달 상관(잘못)": round(same, 2), "다음 달 상관(예측)": round(nxt, 2)})
print("\n시장수익률과의 상관계수")
print(pd.DataFrame(rows).set_index("지표").to_string())
