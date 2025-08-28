from typing import Dict, Union

from fastapi import APIRouter, Depends, Request
from fastapi_azure_auth.user import User

from api.dependencies import AllowRoles, Role
from schemas.hello_world import HelloWorldResponse

router = APIRouter(
    dependencies=[Depends(
        AllowRoles(
            roles=[Role.READER]  # The minimum role the user should have for accessing any endpoint
        ))]
)


@router.get(
    '/hello',
    response_model=HelloWorldResponse,
    summary='Say hello',
    name='hello_world',
    operation_id='helloWorld',
    dependencies=[Depends(AllowRoles(roles=[Role.CONTRIBUTOR]))],
)
async def hello(request: Request) -> Dict[str, Union[str, User]]:
    """
    Wonder who we say hello to?
    """
    user: User = request.state.user
    return {'hello': 'world', 'user': user}


@router.get(
    '/hello_guest',
    response_model=HelloWorldResponse,
    summary='Say hello_guest',
    name='hello_world_guest',
    operation_id='helloWorldGuest',
    dependencies=[Depends(AllowRoles(roles=[Role.READER]))],
)
async def hello_guest(request: Request) -> Dict[str, Union[str, User]]:
    """
    Wonder who we say hello to?
    """
    user: User = request.state.user
    return {'hello': 'world', 'user': user}


@router.get(
    '/hello2',
    response_model=HelloWorldResponse,
    summary='Say hello_guest',
    name='hello_world_guest2',
    operation_id='helloWorldGuest2',
    dependencies=[],
)
async def hello2(request: Request) -> Dict[str, Union[str, User]]:
    """
    Wonder who we say hello to?
    """
    user: User = request.state.user
    return {'hello': 'world', 'user': user}
