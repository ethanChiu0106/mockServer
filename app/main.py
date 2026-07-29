import bcrypt
from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException
from fastapi.responses import JSONResponse

# Setup logging before anything else
from . import logging_config
from .database import lifespan
from .routers import auth, users, websocket, item
from .schemas import ErrorResponse

logging_config.setup_logging()
# Workaround for passlib/bcrypt incompatibility, should be at the entry point of the application
if not hasattr(bcrypt, '__about__'):
    bcrypt.__about__ = type('about', (), {'__version__': '4.1.3'})()

# Create the main FastAPI application instance with the lifespan manager
app = FastAPI(lifespan=lifespan)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    error_code = exc.status_code
    error_message = exc.detail

    # Handle custom error detail format
    if isinstance(exc.detail, dict) and 'error_code' in exc.detail:
        error_code = exc.detail['error_code']
        error_message = exc.detail['message']

    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(code=error_code, msg=error_message).model_dump(),
    )


# Include the routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(websocket.router)
app.include_router(item.router)


@app.get('/')
def read_root():
    """A simple health check endpoint."""
    return {'status': 'Refactored mock server is running'}
