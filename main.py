import logging

from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

from routers.hospitals import router as hospitals_router

app = FastAPI(
    title="Hospital Bulk Processing System",
    description="Bulk CSV upload API that integrates with the Hospital Directory API to create and activate hospital records in batch.\n Assignment by Mohammad Asad",
    version="1.0.0",
)

app.include_router(hospitals_router)
