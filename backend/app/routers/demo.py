from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.demo import DEMO_ACCOUNTS, DEMO_PASSWORD, demo_mode_enabled

router = APIRouter(prefix="/api/demo", tags=["demo"])


class DemoAccountOut(BaseModel):
    role: str
    name: str
    email: str


class DemoAccountsResponse(BaseModel):
    password: str
    accounts: list[DemoAccountOut]


@router.get("/accounts", response_model=DemoAccountsResponse)
def accounts() -> DemoAccountsResponse:
    if not demo_mode_enabled():
        raise HTTPException(status_code=404)
    return DemoAccountsResponse(
        password=DEMO_PASSWORD,
        accounts=[
            DemoAccountOut(role=a.role.value, name=a.name, email=a.email) for a in DEMO_ACCOUNTS
        ],
    )
