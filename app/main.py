"""Initialize the application and register API routers."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

import app.models
from app.api.endpoints.customers import router as customer_router
from app.api.endpoints.orders import router as order_router
from app.api.endpoints.products import router as product_router
from app.core.exceptions import (ApplicationError, CustomerInactiveError,
                                 CustomerNotFoundError,
                                 DuplicateOrderProductError,
                                 ProductInactiveError, ProductNotFoundError)

app = FastAPI()

EXCEPTION_STATUS_CODES = {
    CustomerNotFoundError: 404,
    CustomerInactiveError: 409,
    ProductNotFoundError: 404,
    ProductInactiveError: 409,
    DuplicateOrderProductError: 422,
}


@app.exception_handler(ApplicationError)
def application_exception_handler(
    request: Request,
    exc: ApplicationError,
) -> JSONResponse:
    """Convert application exceptions into HTTP responses."""

    return JSONResponse(
        status_code=EXCEPTION_STATUS_CODES[type(exc)],
        content={"detail": str(exc)},
    )


app.include_router(customer_router)
app.include_router(product_router)
app.include_router(order_router)
