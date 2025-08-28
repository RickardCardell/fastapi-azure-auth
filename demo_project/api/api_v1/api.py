from .endpoints import hello_world
from fastapi import APIRouter

api_router_azure_auth = APIRouter(tags=['hello'])
api_router_azure_auth.include_router(hello_world.router)

