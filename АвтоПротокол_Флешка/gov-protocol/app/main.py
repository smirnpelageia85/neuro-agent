from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from app.routers import auth, meetings, recording, protocols, search, export, admin

app = FastAPI(title="Электронный протокол КК", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth.router)
app.include_router(meetings.router)
app.include_router(recording.router)
app.include_router(protocols.router)
app.include_router(search.router)
app.include_router(export.router)
app.include_router(admin.router)


@app.exception_handler(401)
async def unauthorized_handler(request: Request, exc):
    return RedirectResponse(url="/auth/login", status_code=302)


@app.on_event("startup")
async def startup():
    from app.database import init_db
    init_db()
