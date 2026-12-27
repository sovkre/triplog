# type: ignore
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models

router = APIRouter(prefix="/api/settle", tags=["settle"])

@router.get("/{invite_code}")
def get_settlement(invite_code: str, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(
        models.Trip.invite_code == invite_code.upper()
    ).first()
    if not trip:
        raise HTTPException(status_code=404, detail="여행 방을 찾을 수 없습니다.")

    members = db.query(models.Member).filter(models.Member.trip_id == trip.id).all()
    if not members:
        return {
            "currency": trip.currency,
            "total": 0,
            "per_person": 0,
            "members": [],
            "transfers": [],
        }

    # 각 멤버가 실제로 쓴 금액 집계
    paid_map = {m.id: 0.0 for m in members}
    records = db.query(models.Record).filter(models.Record.trip_id == trip.id).all()
    for r in records:
        if r.member_id in paid_map:
            paid_map[r.member_id] += (r.amount or 0.0)

    total = sum(paid_map.values())
    per_person = total / len(members)

    # 엔·원은 정수, 달러는 센트 단위로 나누고 남는 몫은 앞사람부터 1씩 부담
    unit = 100 if trip.currency == "USD" else 1
    base, rest = divmod(round(total * unit), len(members))
    shares = {m.id: (base + (1 if i < rest else 0)) / unit for i, m in enumerate(members)}

    # 차액 계산 (양수: 받아야 함, 음수: 보내야 함)
    creditors = []
    debtors = []
    member_summary = []

    for m in members:
        paid = round(paid_map[m.id], 2)
        diff = round(paid - shares[m.id], 2)
        member_summary.append({
            "member_id": m.id,
            "nickname": m.nickname,
            "paid": paid,
            "diff": diff,
        })
        if diff > 0:
            creditors.append([m.nickname, diff])
        elif diff < 0:
            debtors.append([m.nickname, -diff])

    # 최소 횟수 송금 매칭
    transfers = []
    i, j = 0, 0
    while i < len(debtors) and j < len(creditors):
        debtor_name, debt_amt = debtors[i]
        creditor_name, cred_amt = creditors[j]
        send_amt = round(min(debt_amt, cred_amt), 2)

        if send_amt > 0:
            transfers.append({
                "from": debtor_name,
                "to": creditor_name,
                "amount": send_amt,
                "currency": trip.currency,
            })

        debtors[i][1] = round(debt_amt - send_amt, 2)
        creditors[j][1] = round(cred_amt - send_amt, 2)
        if debtors[i][1] == 0:
            i += 1
        if creditors[j][1] == 0:
            j += 1

    return {
        "currency": trip.currency,
        "total": round(total, 2),
        "per_person": round(per_person, 2 if unit == 100 else 0),
        "members": member_summary,
        "transfers": transfers,
    }
