from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from payments_api.dependencies import get_service
from payments_api.services.payment_service import PaymentService

router = APIRouter()


class CreateCustomerBody(BaseModel):
    name: str | None = None
    email: str | None = None


@router.post("/customers", status_code=201)
def create_customer(body: CreateCustomerBody, service: PaymentService = Depends(get_service)):
    if not body.name:
        raise HTTPException(status_code=400, detail="name is required")
    if not body.email:
        raise HTTPException(status_code=400, detail="email is required")
    try:
        return service.create_customer(body.name, body.email)
    except ValueError as e:
        msg = str(e)
        if "Email already exists" in msg:
            raise HTTPException(status_code=409, detail=msg)
        if "Name" in msg or "email" in msg.lower() or "Invalid" in msg:
            raise HTTPException(status_code=400, detail=msg)
        raise HTTPException(status_code=500, detail="Something went wrong")
    except Exception:
        raise HTTPException(status_code=500, detail="Something went wrong")


@router.get("/customers/{customer_id}")
def get_customer(customer_id: str, service: PaymentService = Depends(get_service)):
    customer = service.get_customer(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


@router.get("/customers/{customer_id}/payments")
def get_customer_payments(customer_id: str, service: PaymentService = Depends(get_service)):
    customer = service.get_customer(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return service.get_payments_for_customer(customer_id)