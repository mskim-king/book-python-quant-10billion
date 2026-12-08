"""11-2. 실제 데이터 표본 밖 검증 — 신호가 '과거 평균'보다 다음 달 코스피를 더 잘 맞히나?

매달 그 전까지의 데이터로만 회귀를 다시 추정해 다음 달을 예측합니다(워크포워드).
비교 기준은 '지금까지의 평균 수익률'입니다(Welch & Goyal 방식). 표본 밖 R² > 0 이면 기준보다 낫습니다.
"""
import contextlib
import io
from importlib import import_module

import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):
    pf = import_module("26_public_features")
data = pf.feat[pf.sig_cols + ["다음달코스피"]].dropna()
y = data["다음달코스피"].values
FIRST = 60                                                    # 처음 60개월은 학습만


def walk_forward(cols, lam=0.0):
    preds = []
    for i in range(FIRST, len(data)):
        X = np.column_stack([np.ones(i)] + [data[c].values[:i] for c in cols])
        mu, sd = X[:, 1:].mean(0), X[:, 1:].std(0) + 1e-12   # 과거 구간으로만 표준화
        Xs = X.copy(); Xs[:, 1:] = (X[:, 1:] - mu) / sd
        pen = lam * np.eye(Xs.shape[1]); pen[0, 0] = 0
        b = np.linalg.solve(Xs.T @ Xs + pen, Xs.T @ y[:i])
        x_now = np.r_[1, (data[cols].values[i] - mu) / sd]
        preds.append(x_now @ b)
    return np.array(preds)


hist_mean = np.array([y[:i].mean() for i in range(FIRST, len(data))])
actual = y[FIRST:]
sse_base = ((actual - hist_mean) ** 2).sum()


def report(name, pred):
    r2 = 1 - ((actual - pred) ** 2).sum() / sse_base
    hit = (np.sign(pred) == np.sign(actual)).mean()
    return {"모델": name, "표본밖 R²(%)": 100 * r2, "방향 적중률": hit}


rows = [report("기준: 과거 평균", hist_mean)]
singles = {}
for c in pf.sig_cols:
    singles[c] = walk_forward([c])
    rows.append(report(f"단일: {c}", singles[c]))
rows.append(report("전부 넣기(OLS 6개)", walk_forward(pf.sig_cols)))
rows.append(report("전부 넣기(릿지)", walk_forward(pf.sig_cols, lam=50.0)))
rows.append(report("단일 예측 평균(결합)", np.mean(list(singles.values()), axis=0)))
res = pd.DataFrame(rows).set_index("모델")
print(f"표본 밖 {data.index[FIRST]}~{data.index[-1]} · {len(actual)}개월 (학습 시작 {data.index[0]})")
print(f"실제로 오른 달 비율: {(actual > 0).mean():.3f}\n")
print(res.round(3).to_string())

# 코스피 모멘텀 모델이 기준보다 나빠진 부분은 언제 생겼나? (기준 대비 늘어난 오차 제곱합의 연도별 비중)
yr = (data.index[FIRST:] + 1).year                            # 예측 대상 달의 연도
extra = pd.Series((actual - singles["코스피모멘텀12"]) ** 2 - (actual - hist_mean) ** 2).groupby(yr).sum()
print("\n코스피모멘텀12: 기준보다 늘어난 오차의 연도별 비중")
print("  " + ", ".join(f"{y} {v / extra.sum():.0%}" for y, v in extra.items() if abs(v / extra.sum()) >= 0.01))
