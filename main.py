"""
SmartMeal AI — FastAPI application entrypoint.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from auth.router import router as auth_router
from api import (
    users_router,
    restaurants_router,
    menu_items_router,
    schedules_router,
    order_history_router,
    budget_router,
    ai_router,
)
from scheduler.jobs import start_scheduler, stop_scheduler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("smartmeal")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting SmartMeal AI backend...")
    start_scheduler()
    yield
    # Shutdown
    logger.info("Shutting down SmartMeal AI backend...")
    stop_scheduler()


app = FastAPI(
    title="SmartMeal AI",
    description="AI-powered weekly food scheduling platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow the Vite dev server and configurable frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(restaurants_router)
app.include_router(menu_items_router)
app.include_router(schedules_router)
app.include_router(order_history_router)
app.include_router(budget_router)
app.include_router(ai_router)


@app.get("/")
def root():
    return {
        "name": "SmartMeal AI API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}
