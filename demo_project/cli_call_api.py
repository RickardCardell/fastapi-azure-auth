import logging

from httpx import Client
from pydantic_settings import SettingsConfigDict, BaseSettings

class ClientCredentials(BaseSettings):  # type: ignore[misc, valid-type]
    CLIENT_ID: str
    CLIENT_SECRET: str
    APP_CLIENT_ID: str
    TENANT_ID: str

    model_config = SettingsConfigDict(
        env_file='.env.client', env_file_encoding='utf-8',  case_sensitive=True
    )


def main():

    client_settings = ClientCredentials()

    with Client() as client:
        azure_response = client.post(
            url=f'https://login.microsoftonline.com/{client_settings.TENANT_ID}/oauth2/v2.0/token',
            data={
                'grant_type': 'client_credentials',
                'client_id': client_settings.CLIENT_ID,  # the ID of the app reg you created the secret for
                'client_secret': client_settings.CLIENT_SECRET,  # the secret you created
                'scope': f'api://{client_settings.APP_CLIENT_ID}/.default',  # note: NOT .user_impersonation
            }
        )
        token = azure_response.json().get('access_token')
        if not token:
            raise RuntimeError(f"Couldn't get token from azure. Response: {azure_response.json()}")

        print("Got token")
        try:
            url = 'http://localhost:8000/api/v1/hello'
            my_api_response = client.get(
                url,
                headers={'Authorization': f'Bearer {token}'},
            )
            if my_api_response.status_code in [200]:
                print(my_api_response.json())
                print("🥳 Success! 🎉")
                return
            else:
                print(f"Unexpected response from server: {my_api_response.status_code}, {my_api_response.json()}")

        except BaseException as e:
            print(f"Got error from server: {str(repr(e))}")
            pass

        print(f"⛔ Failed to connect to server '{url}'. 🙅")
        return


if __name__ == '__main__':
    main()