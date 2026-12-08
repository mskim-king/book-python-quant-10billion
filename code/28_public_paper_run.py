"""11-3. 실제 데이터 모의 운용 — 검증을 통과 못 한 예측으로 비중을 바꾸면? 예측 없는 위험 관리와 비교

표본 밖 기간(27번과 같음)에 코스피 지수 하나를 대상으로 세 방법을 비교합니다.
  A. 매수 후 보유(비중 100%)
  B. 예측 지수 운용: 결합 예측(27번)이 과거 평균보다 높으면 100%, 낮으면 60%
  C. 변동성 조절: 최근 12개월 변동성이 연 15%를 넘으면 비중을 줄임(06-3, 예측 없음)
코스피 지수는 배당이 빠진 가격지수이고, 현금 부분의 이자는 0으로 둡니다. 비중을 바꿀 때 바뀐 비중 × 0.3% 비용(가정).
"""
import contextlib
import io
from importlib import import_module

import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):
    oos = import_module("27_public_oos")
pf = oos.pf
idx = oos.data.index[oos.FIRST:]                              # 신호를 정한 달(t), 수익은 t+1월
ret_next = pd.Series(oos.actual, index=idx)
combo = pd.Series(np.mean(list(oos.singles.values()), axis=0), index=idx)
hist = pd.Series(oos.hist_mean, index=idx)
vol12 = pf.feat["코스피수익률"].rolling(12).std().mul(np.sqrt(12)).reindex(idx)

weights = {
    "A 매수 후 보유": pd.Series(1.0, index=idx),
    "B 예측 지수 운용": pd.Series(np.where(combo > hist, 1.0, 0.6), index=idx),
    "C 변동성 조절": (0.15 / vol12).clip(upper=1.0),
}
COST = 0.003


def run(w):
    turnover = w.diff().abs().fillna(w.iloc[0])
    return w * ret_next - turnover * COST, turnover


def stats(r):
    cum = (1 + r).cumprod()
    yrs = len(r) / 12
    return {"연수익률": cum.iloc[-1] ** (1 / yrs) - 1, "연변동성": r.std() * np.sqrt(12),
            "MDD": (cum / cum.cummax() - 1).min(), "평균 비중": None}


rows, out = [], {}
for name, w in weights.items():
    r, to = run(w)
    out[name] = r
    s = stats(r); s["평균 비중"] = w.mean(); s["비중 변경 횟수"] = int((w.diff().abs() > 1e-9).sum())
    rows.append({"방법": name, **s})
res = pd.DataFrame(rows).set_index("방법")
print(f"모의 운용 {idx[0] + 1}~{idx[-1] + 1} · {len(idx)}개월 (실제 코스피 월 데이터, 배당 제외)\n")
print(res.round(3).to_string())

yearly = pd.DataFrame({k: (1 + v).groupby((v.index + 1).year).prod() - 1 for k, v in out.items()})
print("\n연도별 수익률 (B − A 차이 포함)")
yearly["B−A"] = yearly["B 예측 지수 운용"] - yearly["A 매수 후 보유"]
print(yearly.round(3).to_string())
print(f"\nB가 A보다 나은 해: {(yearly['B−A'] > 0).sum()} / {len(yearly)}")
