"""10-3. 성능 개선 루프 — 신호를 하나씩 더하고, 빼 보고, 기록하고, 마지막에 한 번만 시험 (가상 데이터)

워크포워드: 매달 '그 전까지의 데이터'로만 릿지 회귀를 다시 학습해 다음 달을 예측합니다.
선택 구간(37~72번째 달)에서 실험을 비교하고, 보관 구간(마지막 23개월)은 최종 1회만 봅니다.
"""
import numpy as np
import pandas as pd
from sample_data import make_alt_data

rets, stock, macro, sens = make_alt_data()
fwd = rets.shift(-1)
rng = np.random.default_rng(5)
for k in range(1, 11):
    stock[f"무작위{k:02d}"] = pd.DataFrame(rng.normal(0, 1, rets.shape), index=rets.index, columns=rets.columns)
z = {k: v.sub(v.mean(axis=1), axis=0).div(v.std(axis=1) + 1e-9, axis=0).clip(-3, 3) for k, v in stock.items()}
months = rets.index[:-1]
SELECT, HOLD = range(36, 72), range(72, len(months))


def walk_forward(features, idx, lam=50.0):
    """idx 의 각 달마다 그 이전 달들로 학습 → 그 달 신호로 다음 달 예측, 월별 순위 IC 반환."""
    ics = []
    for i in idx:
        X = np.vstack([np.column_stack([z[f].loc[t] for f in features]) for t in months[:i]])
        y = np.concatenate([fwd.loc[t].values for t in months[:i]])
        w = np.linalg.solve(X.T @ X + lam * np.eye(len(features)), X.T @ y)
        pred = np.column_stack([z[f].loc[months[i]] for f in features]) @ w
        ics.append(np.corrcoef(pd.Series(pred).rank(), fwd.loc[months[i]].rank().values)[0, 1])
    return np.array(ics)


base = ["공시서프라이즈"]
experiments = {
    "E0 기준선(공시)": base,
    "E1 +고객사": base + ["고객사수익률"],
    "E2 +원자재연동": base + ["고객사수익률", "원자재연동"],
    "E3 +소문·무작위10": base + ["고객사수익률", "원자재연동", "소문점수"] + [f"무작위{k:02d}" for k in range(1, 11)],
}
log = []
for name, feats in experiments.items():
    ic = walk_forward(feats, SELECT)
    log.append({"실험": name, "신호 수": len(feats), "선택구간 IC": ic.mean(), "IC>0 비율": (ic > 0).mean()})
log = pd.DataFrame(log).set_index("실험")
print(f"[1] 실험 비교 (선택 구간 {len(SELECT)}개월, 워크포워드)")
print(log.round(3).to_string())

print("\n[2] 빼 보기(ablation): E2에서 하나씩 뺐을 때 선택구간 IC 변화")
full = log.loc["E2 +원자재연동", "선택구간 IC"]
for f in experiments["E2 +원자재연동"]:
    rest = [x for x in experiments["E2 +원자재연동"] if x != f]
    print(f"  {f:<8} 빼면 {walk_forward(rest, SELECT).mean() - full:+.3f}")

best = log["선택구간 IC"].idxmax()
hold = walk_forward(experiments[best], HOLD)
print(f"\n[3] 선택: {best} → 보관 구간 {len(HOLD)}개월 1회 시험 IC {hold.mean():.3f} (IC>0 비율 {(hold > 0).mean():.2f})")
log.assign(보관구간_IC=[hold.mean() if n == best else np.nan for n in log.index]).round(4).to_csv("outputs/21_experiments.csv", encoding="utf-8-sig")
