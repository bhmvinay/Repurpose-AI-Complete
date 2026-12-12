from pydantic import BaseModel


class GoogleOAuthCallback(BaseModel):
    code: str
    state: str | None = None


class OAuthAuthorizeResponse(BaseModel):
    authorization_url: str
    state: str
