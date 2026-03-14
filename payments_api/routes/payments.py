from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from payments_api.dependencies import get_service
from payments_api.services.payment_service import PaymentService

router = APIRouter()


class CreatePaymentBody(BaseModel):
    customerId: str | None = None
    amount: int | float | None = None
    currency: str | None = None


@router.post("/payments", status_code=201)
def create_payment(body: CreatePaymentBody, service: PaymentService = Depends(get_service)):
    if body.customerId is None:
        raise HTTPException(status_code=400, detail="customerId is required")
    if body.amount is None:
        raise HTTPException(status_code=400, detail="amount is required")
    if body.currency is None:
        raise HTTPException(status_code=400, detail="currency is required")
    try:
        return service.create_payment(body.customerId, body.amount, body.currency)
    except ValueError as e:
        msg = str(e)
        if "not found" in msg.lower():
            raise HTTPException(status_code=404, detail=msg)
        raise HTTPException(status_code=400, detail=msg)
    except Exception:
        raise HTTPException(status_code=500, detail="Something went wrong")


@router.get("/payments")
def list_payments(service: PaymentService = Depends(get_service)):
    try:
        return service.get_all_payments()
    except Exception:
        raise HTTPException(status_code=500, detail="Something went wrong")


@router.get("/payments/{payment_id}")
def get_payment(payment_id: str, service: PaymentService = Depends(get_service)):
    payment = service.get_payment(payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    return payment


@router.post("/payments/{payment_id}/capture")
def capture_payment(payment_id: str, service: PaymentService = Depends(get_service)):
    try:
        return service.capture(payment_id)
    except ValueError as e:
        msg = str(e)
        if "not found" in msg.lower():
            raise HTTPException(status_code=404, detail=msg)
        raise HTTPException(status_code=409, detail=msg)
    except Exception:
        raise HTTPException(status_code=500, detail="Something went wrong")


@router.post("/payments/{payment_id}/fail")
def fail_payment(payment_id: str, service: PaymentService = Depends(get_service)):
    try:
        return service.fail(payment_id)
    except ValueError as e:
        msg = str(e)
        if "not found" in msg.lower():
            raise HTTPException(status_code=404, detail=msg)
        raise HTTPException(status_code=409, detail=msg)
    except Exception:
        raise HTTPException(status_code=500, detail="Something went wrong")