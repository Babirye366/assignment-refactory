from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from payments_api.dependencies import get_service
from payments_api.services.payment_service import PaymentService

router = APIRouter()


class CreateRefundBody(BaseModel):
    paymentId: str | None = None
    amount: int | float | None = None


@router.post("/refunds", status_code=201)
def create_refund(body: CreateRefundBody, service: PaymentService = Depends(get_service)):
    if body.paymentId is None:
        raise HTTPException(status_code=400, detail="paymentId is required")
    if body.amount is None:
        raise HTTPException(status_code=400, detail="amount is required")
    try:
        return service.refund(body.paymentId, body.amount)
    except ValueError as e:
        msg = str(e)
        if "not found" in msg.lower():
            raise HTTPException(status_code=404, detail=msg)
        if "exceeds" in msg.lower():
            raise HTTPException(status_code=422, detail=msg)
        raise HTTPException(status_code=400, detail=msg)
    except Exception:
        raise HTTPException(status_code=500, detail="Something went wrong")


@router.get("/refunds/{refund_id}")
def get_refund(refund_id: str, service: PaymentService = Depends(get_service)):
    refund = service.get_refund(refund_id)
    if not refund:
        raise HTTPException(status_code=404, detail="Refund not found")
    return refund