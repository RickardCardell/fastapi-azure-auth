import logging
from argparse import ArgumentParser
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import uvicorn
from api.api_v1.api import api_router_azure_auth
from api.dependencies import azure_scheme, ValidateUserScopes
from core.config import settings
from fastapi import FastAPI, Security
from fastapi.middleware.cors import CORSMiddleware


logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(module)s %(funcName)s %(message)s')
log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Load OpenID config on startup.
    """
    await azure_scheme.openid_config.load_config()
    yield


app = FastAPI(
    openapi_url=f'{settings.API_V1_STR}/openapi.json',
    swagger_ui_oauth2_redirect_url='/oauth2-redirect',
    swagger_ui_init_oauth={
        'usePkceWithAuthorizationCodeGrant': True,
        'clientId': settings.OPENAPI_CLIENT_ID,
        'additionalQueryStringParams': {'prompt': 'consent'},
        'scopes': settings.SCOPE_NAME,
    },
    version='1.0.0',
    description='## Welcome to my API! \n This is my description, written in `markdown`',
    title=settings.PROJECT_NAME,
    lifespan=lifespan,
)

# Set all CORS enabled origins
if settings.BACKEND_CORS_ORIGINS:  # pragma: no cover
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=['*'],
        allow_headers=['*'],
    )


app.include_router(
    api_router_azure_auth,
    prefix=settings.API_V1_STR,
    dependencies=[
        Security(azure_scheme),
        Security(ValidateUserScopes(scopes=["user_impersonation"])),
    ],
)

from pydantic import BaseModel

class Subscription(BaseModel):
    username: str
    monthly_fee: float


@app.webhooks.post("new-subscription")
def new_subscription(body: Subscription):
    """
    When a new user subscribes to your service we'll send you a POST request with this
    data to the URL that you register for the event `new-subscription` in the dashboard.
    """


# app.include_router(
#     api_router_multi_auth,
#     prefix=settings.API_V1_STR,
#     # Dependencies specified on the API itself
# )
# app.include_router(
#     api_router_graph,
#     prefix=settings.API_V1_STR,
#     # Dependencies specified on the API itself
# )


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--api', action='store_true')
    parser.add_argument('--reload', action='store_true')
    args = parser.parse_args()
    if args.api:
        uvicorn.run('main:app', reload=args.reload)
    else:
        raise ValueError('No valid combination of arguments provided.')
