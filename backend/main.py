from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from routes import auth, lookups, report, trips


app = FastAPI()


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Only the message and field. The default response also echoes the submitted value back,
    # which could be a password, and it crashes with a 500 on a JSON value like NaN.
    errors = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})


app.include_router(auth.router)
app.include_router(lookups.router)
app.include_router(trips.router)
app.include_router(report.router)
