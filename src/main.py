from fastapi import FastAPI

from routers import video_controller
from routers import analysis_controller

app = FastAPI()

app.include_router(video_controller.router)
app.add_middleware(analysis_controller.router)