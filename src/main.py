from fastapi import FastAPI

from routers import video_controller

app = FastAPI()

app.include_router(video_controller.router)