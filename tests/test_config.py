from app.core.config import Settings


def test_render_external_url_is_allowed_as_browser_origin():
    settings = Settings(
        RENDER_EXTERNAL_URL="https://text-analyzer-app.onrender.com/",
        CORS_ORIGINS="http://localhost:5173",
    )

    assert settings.allowed_origins == [
        "http://localhost:5173",
        "https://text-analyzer-app.onrender.com",
    ]
