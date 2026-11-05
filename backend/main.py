from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes import auth, lookups, report, trips


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(lookups.router)
app.include_router(trips.router)
app.include_router(report.router)
