from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    SUPABASE_URL: str
    SUPABASE_SERVICE_ROLE_KEY: str
    FRONTEND_URL: str = "http://localhost:3000"

    # Email (Resend). Without a key, emails are skipped and everything else still works.
    RESEND_API_KEY: str = ""
    # The domain here must be verified in Resend.
    EMAIL_FROM: str = "Point Zero <notifications@frompointzero.com>"
    # Where messages from the site's contact form are delivered.
    CONTACT_EMAIL: str = "buildatpointzero@gmail.com"


settings = Settings()