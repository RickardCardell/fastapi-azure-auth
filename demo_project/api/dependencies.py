import logging
from enum import StrEnum, auto
from typing import List, Self

from core.config import settings
from fastapi import Depends

from fastapi_azure_auth import (
    SingleTenantAzureAuthorizationCodeBearer,
)
from fastapi_azure_auth.exceptions import ForbiddenHttp
from fastapi_azure_auth.user import User

log = logging.getLogger(__name__)


azure_scheme = SingleTenantAzureAuthorizationCodeBearer(
    app_client_id=settings.APP_CLIENT_ID,
    scopes={
        f'api://{settings.APP_CLIENT_ID}/user_impersonation': '**No client secret needed, leave blank**',  # Scopes that will be presented in Swagger. Not for validation
        # f'api://{settings.APP_CLIENT_ID}/contributor': '**No client secret needed, leave blank**',
    },
    tenant_id=settings.TENANT_ID,
    allow_guest_users=True,  ## Tillåter annars inte mitt personliga konto. Sätt annars till FALSE!!!!!
)


class ValidateUserScopes:
    def __init__(self, scopes: List[str]) -> None:
        self.scopes = set(scopes)

    async def __call__(self, user: User = Depends(azure_scheme)) -> None:
        """Check user scopes from the jwt token. Supports only v2 api-version"""
        # valid authentication methods of the client
        if user.azpacr not in ["0", "1", "2"]:
            raise ValueError(f"Unexpected auth type: '{user.azpacr}'")

        # Validate scopes. Only relevant for real users. Not for app tokens ("1") or certificates ("2")
        # https://learn.microsoft.com/en-us/entra/identity-platform/access-token-claims-reference
        if user.azpacr == "0":
            for scope in self.scopes:
                token_scopes = user.scp
                if scope not in token_scopes:
                    raise ForbiddenHttp(f"Required scope missing: '{scope}'. Scopes in token: '{token_scopes}'")


class Role(StrEnum):
    """Available AppRoles. Assigned in the App Registration/"""

    CONTRIBUTOR = auto()
    READER = auto()

    def implicit_roles(self) -> List[Self]:
        if self == self.CONTRIBUTOR:
            return [self.READER]
        if self == self.READER:
            return []
        else:
            raise NotImplementedError(f"Implicit roles for role '{self}' not implemented")

    def implicit_roles_str(self) -> List[str]:
        return [str(role) for role in self.implicit_roles()]


def validate_user_has_role(allowed_roles: List[Role], user: User = Depends(azure_scheme)) -> None:
    """
    Validate that a user is in the `AdminUser` role in order to access the API.
    Raises a 401 authentication error if not.
    """

    if len(allowed_roles) != 0 and len(user.roles) == 0:
        raise ForbiddenHttp(f"User is not part of any roles for the application it tries to access.")

    implicit_user_roles = []
    for user_role in user.roles:
        implicit_user_roles.extend(Role(user_role).implicit_roles_str())

    for role in allowed_roles:

        if str(role) in user.roles:
            logging.info(f"User is direct part of allowed role {role}.")
            return

        if str(role) in implicit_user_roles:
            logging.info(f"User is indirect part of allowed role {role}.")
            return

    allowed_roles_str = [str(r) for r in allowed_roles]
    raise ForbiddenHttp(f"User is not in any of the allowed roles: '{allowed_roles_str}'")


class AllowRoles:
    def __init__(self, roles: List[Role]) -> None:
        self.roles = list(set(roles))

    async def __call__(self, user: User = Depends(azure_scheme)) -> None:
        logging.info(f"Validating roles")
        validate_user_has_role(allowed_roles=self.roles, user=user)


#
# class IssuerFetcher:
#     def __init__(self) -> None:
#         """
#         Example class for multi tenant apps, that caches issuers for an hour
#         """
#         self.tid_to_iss: dict[str, str] = {}
#         self._config_timestamp: Optional[datetime] = None
#
#     async def __call__(self, tid: str) -> str:
#         """
#         Check if memory cache needs to be updated or not, and then returns an issuer for a given tenant
#         :raises Unauthorized when it's not a valid tenant
#         """
#         refresh_time = datetime.now() - timedelta(hours=1)
#         if not self._config_timestamp or self._config_timestamp < refresh_time:
#             self._config_timestamp = datetime.now()
#             # logic to find your allowed tenants and it's issuers here
#             # (This example cache in memory for 1 hour)
#             self.tid_to_iss = {
#                 'intility_tenant_id': 'https://login.microsoftonline.com/intility_tenant/v2.0',
#             }
#         try:
#             return self.tid_to_iss[tid]
#         except Exception as error:
#             log.exception('`iss` not found for `tid` %s. Error %s', tid, error)
#             raise UnauthorizedHttp('You must be an Intility customer to access this resource')
#
#
# issuer_fetcher = IssuerFetcher()
#
# azure_scheme_auto_error_false = MultiTenantAzureAuthorizationCodeBearer(
#     app_client_id=settings.APP_CLIENT_ID,
#     scopes={
#         f'api://{settings.APP_CLIENT_ID}/user_impersonation': 'User impersonation',
#     },
#     validate_iss=True,
#     iss_callable=issuer_fetcher,
#     auto_error=False,
# )
#
# azure_scheme_auto_error_false_b2c = B2CMultiTenantAuthorizationCodeBearer(
#     app_client_id=settings.APP_CLIENT_ID,
#     openapi_authorization_url=str(settings.AUTH_URL),
#     openapi_token_url=str(settings.TOKEN_URL),
#     openid_config_url=str(settings.CONFIG_URL),
#     scopes={
#         f'api://{settings.APP_CLIENT_ID}/user_impersonation': 'User impersonation',
#     },
#     validate_iss=True,
#     iss_callable=issuer_fetcher,
#     auto_error=False,
# )
#
#
# api_key_auth_auto_error_false = APIKeyHeader(name='TEST-API-KEY', auto_error=False)
#
#
# async def multi_auth(
#     azure_auth: Optional[User] = Depends(azure_scheme_auto_error_false),
#     api_key: Optional[str] = Depends(api_key_auth_auto_error_false),
# ) -> Union[User, str]:
#     """
#     Example implementation.
#     """
#     if azure_auth:
#         return azure_auth
#     if api_key == 'JonasIsCool':
#         return api_key
#     raise UnauthorizedHttp('You must either provide a valid bearer token or API key')
#
#
# async def multi_auth_b2c(
#     azure_auth: Optional[User] = Depends(azure_scheme_auto_error_false_b2c),
#     api_key: Optional[str] = Depends(api_key_auth_auto_error_false),
# ) -> Union[User, str]:
#     """
#     Example implementation.
#     """
#     if azure_auth:
#         return azure_auth
#     if api_key == 'JonasIsCool':
#         return api_key
#     raise UnauthorizedHttp('You must either provide a valid bearer token or API key')
