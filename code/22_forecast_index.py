"""10-4. 예측 지수 만들기 — 종목 예측 점수(0~100)와 시장 예측 지수(0~100) (가상 데이터)

모든 가중치·방향·기준은 '그 시점 이전 데이터'로만 정합니다(미래 정보 금지).
"""
import numpy as np
import pandas as pd
from sample_data import make_alt_data

rets, stock, macro, sens = make_alt_data()
fwd = rets.shift(-1)
months = rets.index[:-1]
sigs = ["공시서프라이즈", "고객사수익률", "원자재연동"]
z = {k: stock[k].sub(stock[k].mean(axis=1), axis=0).div(stock[k].std(axis=1) + 1e-9, axis=0).clip(-3, 3) for k in sigs}
ic = pd.DataFrame({k: [np.corrcoef(z[k].loc[t].rank(), fwd.loc[t].rank())[0, 1] for t in months] for k in sigs}, index=months)

# ── (1) 종목 예측 점수: 최근 36개월 IC로 가중 합산 → 0~100 백분위
t_now = rets.index[-1]                                    # 마지막 달 말(다음 달은 아직 모름)
past_ic = ic.iloc[-36:].mean().clip(lower=0)              # 음수 IC 신호는 0으로
w = past_ic / past_ic.sum()
raw = sum(w[k] * z[k].loc[t_now] for k in sigs)
score = (raw.rank(pct=True) * 100).round(0)
print("[1] 종목 예측 점수 — 신호 가중치(최근 36개월 IC 기준)")
print("  " + ", ".join(f"{k} {past_ic[k]:.3f} → {w[k]:.2f}" for k in sigs))
top = pd.DataFrame({"원점수": raw.round(2), "예측점수(0~100)": score}).sort_values("원점수", ascending=False)
print(f"\n  {t_now:%Y-%m} 말 기준 상위 5종목")
print(top.head(5).to_string())

# ── (2) 시장 예측 지수: 지표별 방향(과거 상관 부호)×확장 z점수 → 평균 → 확장 백분위
mkt_next = macro["시장수익률"].shift(-1)
ind = macro[["해외지수", "예탁금증가율", "심리지수", "정세위험"]]
rows = []
for i in range(36, len(macro)):          # 마지막 달은 다음 달 결과 없이 지수만 계산
    past = ind.iloc[:i]                                    # i번째 달 이전까지만 사용
    sign = np.sign([past[c].corr(mkt_next.iloc[:i]) for c in ind])      # 마지막 짝(i-1→i)은 i월 말에 알 수 있음
    zz = (ind.iloc[i] - past.mean()) / past.std()
    rows.append({"날짜": macro.index[i], "합성": float((sign * zz).mean()), "다음달시장": mkt_next.iloc[i]})
mi = pd.DataFrame(rows).set_index("날짜")
mi["지수"] = [(mi["합성"].iloc[:k + 1] <= mi["합성"].iloc[k]).mean() * 100 for k in range(len(mi))]
mi["구간"] = pd.cut(mi["지수"], [-1, 40, 60, 101], labels=["낮음(<40)", "중간(40~60)", "높음(≥60)"])
print(f"\n[2] 시장 예측 지수 — 표본 밖 {mi['다음달시장'].notna().sum()}개월, 구간별 다음 달 시장수익률")
print(mi.groupby("구간", observed=True)["다음달시장"].agg(["count", "mean"]).rename(columns={"count": "개월", "mean": "평균"}).round(4).to_string())
print("\n  마지막 판단에 쓴 지표 방향:", {c: int(v) for c, v in zip(ind.columns, sign)})
print(f"  {macro.index[-1]:%Y-%m} 말 시장 예측 지수: {mi['지수'].iloc[-1]:.0f}")
mi.round(4).to_csv("outputs/22_market_index.csv", encoding="utf-8-sig")
