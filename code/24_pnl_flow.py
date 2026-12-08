"""10-6. 예측에서 수익까지 — 점수 상위 종목 보유 → 거래비용 차감 → 성과 분해 → 신호 감시 (가상 데이터)

매달 말 종목 예측 점수(최근 36개월 IC 가중, 과거 정보만) 상위 8종목을 같은 비중으로 사서 한 달 보유합니다.
비교 기준: 40종목 동일 비중. 거래비용은 '매매금액의 0.3%'로 가정합니다(수수료·세금·슬리피지 합산 가정).
"""
import contextlib
import io
from importlib import import_module

import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):
    fi = import_module("22_forecast_index")
rets, z, ic, sigs = fi.rets, fi.z, fi.ic, fi.sigs
COST, TOP_N = 0.003, 8

rows, prev_w = [], pd.Series(0.0, index=rets.columns)
for i in range(36, len(rets) - 1):
    t, nxt = rets.index[i], rets.index[i + 1]
    pic = ic.iloc[i - 36:i].mean().clip(lower=0)             # i월 말에 알 수 있는 IC(그 전 달까지)
    w_sig = pic / pic.sum() if pic.sum() > 0 else pd.Series(1 / len(sigs), index=sigs)
    raw = sum(w_sig[k] * z[k].loc[t] for k in sigs)
    w = pd.Series(0.0, index=rets.columns)
    w[raw.nlargest(TOP_N).index] = 1 / TOP_N
    turnover = (w - prev_w).abs().sum()
    gross = float((w * rets.loc[nxt]).sum())
    bench = float(rets.loc[nxt].mean())
    rows.append({"월": nxt, "전략(비용 전)": gross, "비용": turnover * COST, "기준": bench, "회전율": turnover})
    prev_w = w * (1 + rets.loc[nxt]) / (1 + gross)          # 한 달 뒤 비중이 가격 따라 변함
r = pd.DataFrame(rows).set_index("월")
r["전략(비용 후)"] = r["전략(비용 전)"] - r["비용"]


def stats(x):
    cum = (1 + x).cumprod()
    return {"연수익률": cum.iloc[-1] ** (12 / len(x)) - 1, "연변동성": x.std() * np.sqrt(12),
            "MDD": (cum / cum.cummax() - 1).min()}


print(f"[1] 성과 ({r.index[0]:%Y-%m} ~ {r.index[-1]:%Y-%m}, {len(r)}개월)")
print(pd.DataFrame({k: stats(r[k]) for k in ["기준", "전략(비용 전)", "전략(비용 후)"]}).T.round(3).to_string())

ex_g, cost = (r["전략(비용 전)"] - r["기준"]).mean(), r["비용"].mean()
print("\n[2] 월평균 수익 흐름 (기준 대비)")
print(f"  예측이 만든 초과수익(비용 전) {ex_g:+.2%}")
print(f"  − 거래비용 (월평균 회전율 {r['회전율'].mean():.0%} × 0.3%)  {-cost:+.2%}")
print(f"  = 남는 초과수익(비용 후)       {ex_g - cost:+.2%}")
print(f"  초과수익이 플러스인 달 비율    {((r['전략(비용 후)'] - r['기준']) > 0).mean():.0%}")

roll = ic.mean(axis=1).rolling(12).mean().shift(1).loc[r.index[0]:]   # t월 IC는 t+1월 말에 확정 → 한 칸 미룸
alerts = roll[roll < 0]
print("\n[3] 신호 감시: 최근 12개월 평균 IC(세 신호 평균)가 0 아래로 내려간 달")
print("  " + (", ".join(f"{d:%Y-%m}({v:+.3f})" for d, v in alerts.items()) if len(alerts) else "없음"))
print(f"  마지막 값 {roll.iloc[-1]:+.3f}")
