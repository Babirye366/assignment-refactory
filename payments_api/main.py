from fastapi import FastAPI
from payments_api.routes.customers import router as customers_router
from payments_api.routes.payments import router as payments_router
from payments_api.routes.refunds import router as refunds_router

app = FastAPI(title="Fake Payment Server")

app.include_router(customers_router)
app.include_router(payments_router)
app.include_router(refunds_router)