"""11-1. 공개 데이터로 신호 만들기 — 월말에 알 수 있는 값만 남기고, 다음 달 코스피 수익률과 붙이기

data/public_monthly.csv (25번 예제로 받은 실제 데이터)만 읽습니다.
발표 시점을 확인하지 못한 지표(소비자심리, 지정학위험)는 보수적으로 한 달 미룹니다.
"""
import numpy as np
import pandas as pd

raw = pd.read_csv("data/public_monthly.csv", index_col="월")
raw.index = pd.PeriodIndex(raw.index, freq="M")

LAG = {"미국주가": 0, "WTI": 0, "원달러": 0, "소비자심리": 1, "지정학위험_한국": 1}   # 미루는 개월 수


def make_features(raw: pd.DataFrame) -> pd.DataFrame:
    """t월 행 = t월 말에 알 수 있는 신호들 + t+1월 코스피 수익률(목표)."""
    f = pd.DataFrame(index=raw.index)
    f["코스피모멘텀12"] = raw["KOSPI"].pct_change(12)                 # 지난 12개월 수익률
    f["미국주가변화"] = raw["미국주가"].pct_change().shift(LAG["미국주가"])
    f["유가변화"] = raw["WTI"].pct_change().shift(LAG["WTI"])
    f["원달러변화"] = raw["원달러"].pct_change().shift(LAG["원달러"])
    f["소비자심리"] = raw["소비자심리"].shift(LAG["소비자심리"])
    f["지정학위험"] = raw["지정학위험_한국"].shift(LAG["지정학위험_한국"])
    f["코스피수익률"] = raw["KOSPI"].pct_change()                    # 같은 달(비교용)
    f["다음달코스피"] = f["코스피수익률"].shift(-1)                   # 목표
    return f


feat = make_features(raw)
sig_cols = ["코스피모멘텀12", "미국주가변화", "유가변화", "원달러변화", "소비자심리", "지정학위험"]

if __name__ == "__main__":
    print(f"원자료 {raw.index.min()}~{raw.index.max()} · {len(raw)}개월")
    print("미룬 개월 수:", LAG)
    rows = []
    for c in sig_cols:
        d = feat[[c, "코스피수익률", "다음달코스피"]].dropna()
        n = len(d)
        nxt = d[c].corr(d["다음달코스피"])
        rows.append({"신호": c, "같은 달 상관": d[c].corr(d["코스피수익률"]), "다음 달 상관": nxt,
                     "t값(근사)": nxt * np.sqrt((n - 2) / (1 - nxt ** 2)), "개월": n})
    print("\n코스피 월수익률과의 상관 (실제 데이터)")
    print(pd.DataFrame(rows).set_index("신호").round(3).to_string())
