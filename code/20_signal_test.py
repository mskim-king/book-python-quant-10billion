"""10-2. 신호 검증 — 순위 IC·t값·5분위 차이로 '진짜 신호'와 '우연'을 가려내기 (가상 데이터)

t월 말 신호 → t+1월 수익률. 정답(가정): 공시·고객사·원자재연동은 효과 있음, 소문점수는 없음.
여기에 효과가 전혀 없는 무작위 신호 20개를 섞어 '여러 번 시험'의 함정도 확인합니다.
"""
import numpy as np
import pandas as pd
from sample_data import make_alt_data

rets, stock, macro, sens = make_alt_data()
fwd = rets.shift(-1)                                  # t월 행에 t+1월 수익률
rng = np.random.default_rng(99)
for k in range(1, 21):
    stock[f"무작위{k:02d}"] = pd.DataFrame(rng.normal(0, 1, rets.shape), index=rets.index, columns=rets.columns)


def rank_ic(sig: pd.DataFrame) -> pd.Series:
    """월마다 신호 순위와 다음 달 수익률 순위의 상관(스피어만)."""
    out = {}
    for t in sig.index[:-1]:
        out[t] = np.corrcoef(sig.loc[t].rank(), fwd.loc[t].rank())[0, 1]
    return pd.Series(out)


def quintile_spread(sig: pd.DataFrame) -> float:
    """상위 20% − 하위 20% 종목의 다음 달 수익률 차이 평균(월)."""
    vals = []
    for t in sig.index[:-1]:
        q = pd.qcut(sig.loc[t].rank(method="first"), 5, labels=False)
        vals.append(fwd.loc[t][q == 4].mean() - fwd.loc[t][q == 0].mean())
    return float(np.mean(vals))


rows = []
for name, sig in stock.items():
    ic = rank_ic(sig)
    t_stat = ic.mean() / (ic.std() / np.sqrt(len(ic)))
    rows.append({"신호": name, "IC평균": ic.mean(), "IC>0 비율": (ic > 0).mean(),
                 "t값": t_stat, "5분위차(월)": quintile_spread(sig)})
res = pd.DataFrame(rows).set_index("신호")
print(f"검증 기간 {len(rets) - 1}개월 · 종목 {rets.shape[1]}개\n")
fmt = res.loc[["공시서프라이즈", "고객사수익률", "원자재연동", "소문점수"]].copy()
print(fmt.round({"IC평균": 3, "IC>0 비율": 2, "t값": 2, "5분위차(월)": 4}).to_string())
rand = res.filter(like="무작위", axis=0)
print(f"\n무작위 신호 20개 중 |t| > 1.96 : {(rand["t값"].abs() > 1.96).sum()}개, |t| > 3 : {(rand['t값'].abs() > 3).sum()}개")
print(f"무작위 신호 중 가장 큰 |t| : {rand["t값"].abs().max():.3f} ({rand['t값'].abs().idxmax()})")
