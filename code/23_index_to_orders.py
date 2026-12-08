"""10-5. 예측 지수 → 주문서 — 목표 비중을 정하고, 현재 잔고와 비교해 주문을 만들고, 보내기 전에 점검 (가상)

실제 주문은 보내지 않습니다(DRY_RUN). 증권사 API 연결은 07장을 참고하세요.
"""
import contextlib
import io
from importlib import import_module

import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):          # 22번 예제의 출력은 숨기고 결과만 사용
    fi = import_module("22_forecast_index")

DRY_RUN = True
CASH_TOTAL = 10_000_000                                   # 가상 계좌 평가금액(원)
TOP_N, MAX_W, MIN_ORDER = 8, 0.15, 50_000
LIMITS = {"주문 건수": 20, "주문 총액 비율": 0.5}

# 1) 시장 예측 지수 → 주식 비중
m_idx = fi.mi["지수"].iloc[-1]
equity = 1.0 if m_idx >= 60 else 0.7 if m_idx >= 40 else 0.4
# 2) 종목 예측 점수 → 상위 N 종목 동일 비중(종목당 상한)
picks = fi.score.sort_values(ascending=False).head(TOP_N).index
target_w = pd.Series(min(equity / TOP_N, MAX_W), index=picks)
# 3) 현재 가격·잔고(가상) → 목표 수량과 주문 수량
price = (10_000 * (1 + fi.rets).cumprod()).iloc[-1].round(-1).astype(int)
holding = pd.Series({"S06": 30, "S12": 40, "S21": 25, "S35": 10})      # 가상 잔고(주)
names = sorted(set(picks) | set(holding.index))
book = pd.DataFrame({"가격": price[names], "현재수량": holding.reindex(names).fillna(0).astype(int)})
book["목표비중"] = target_w.reindex(names).fillna(0)
book["목표수량"] = np.floor(book["목표비중"] * CASH_TOTAL / book["가격"]).astype(int)
book["주문수량"] = book["목표수량"] - book["현재수량"]
book["주문금액"] = (book["주문수량"] * book["가격"]).astype(int)
orders = book[(book["주문수량"] != 0) & (book["주문금액"].abs() >= MIN_ORDER)].copy()
orders["구분"] = np.where(orders["주문수량"] > 0, "매수", "매도")

print(f"시장 예측 지수 {m_idx:.0f} → 주식 비중 {equity:.0%} · 상위 {TOP_N}종목 각 {target_w.iloc[0]:.1%}")
print(orders[["구분", "가격", "현재수량", "목표수량", "주문수량", "주문금액"]].to_string())

# 4) 보내기 전 점검(하나라도 실패하면 전체 중단)
checks = {
    "주문 건수": (len(orders), len(orders) <= LIMITS["주문 건수"]),
    "주문 총액 비율": (round(orders["주문금액"].abs().sum() / CASH_TOTAL, 3),
                  orders["주문금액"].abs().sum() / CASH_TOTAL <= LIMITS["주문 총액 비율"]),
    "종목당 상한": (round(book["목표비중"].max(), 3), book["목표비중"].max() <= MAX_W),
    "가격 0 이하 없음": (int((book["가격"] <= 0).sum()), bool((book["가격"] > 0).all())),
}
print("\n주문 전 점검")
for k, (v, ok) in checks.items():
    print(f"  {'통과' if ok else '실패'}  {k}: {v}")
ok_all = all(ok for _, ok in checks.values())
if ok_all:
    print("\n" + ("DRY_RUN: 주문을 보내지 않고 기록만 남깁니다." if DRY_RUN else "주문 전송"))
else:
    days = int(np.ceil(orders["주문금액"].abs().sum() / CASH_TOTAL / LIMITS["주문 총액 비율"]))
    print(f"\n점검 실패: 주문을 중단합니다. → 같은 주문을 {days}일에 나눠 다시 점검하세요.")
