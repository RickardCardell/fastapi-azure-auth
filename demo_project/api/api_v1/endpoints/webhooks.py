from typing import Annotated, Literal
from fastapi import Body, FastAPI
import httpx
from pydantic import BaseModel

app = FastAPI()

fake_db = {}

async def set_webhook_url_for_user(user_id: int, webhook_url: str):
    fake_db[user_id] = webhook_url

async def get_webhook_urls():
    return list(fake_db.values())


class NewUserNotification(BaseModel):
    user_name: str


class WebHookResponse(BaseModel):
    status: Literal["ok", "error"]

# We create the route below just to document the format of webhook url we expect
# from the client
@app.webhooks.post("new-user-webhook")
async def my_webhook(notification_data: NewUserNotification):
    """
    When a new user is added we'll send you a POST request with this
    data to the URL that you register for the event `new-user-webhook` via `set-webhook`
    endpoint.
    """
    pass


@app.post("/set-webhook")
async def set_webhook(
    user_id: int,
    webhook_url: Annotated[
        str,
        Body(
            description="See info about webhook at 'Webhooks\\new-user-webhook' section",
            embed=True,
        )
    ],
):
    await set_webhook_url_for_user(user_id, webhook_url)
    return "Ok"


@app.post('/add-user')
async def create_user(user_name: str):
    # TODO: Check everyfing and add user to the DB..

    # Notify clients by sending notifications to webhook urls
    notification_data = NewUserNotification(user_name=user_name)
    webhook_urls = await get_webhook_urls()
    async with httpx.AsyncClient() as client:
        for webhook_url in webhook_urls:
            resp = await client.post(webhook_url, json=notification_data.model_dump_json())
            if (resp.status_code != 200) or (resp.json().get("status") != "ok"):
                print(f"Failed to send notification to {webhook_url}")
