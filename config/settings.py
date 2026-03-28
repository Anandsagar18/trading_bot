# config/settings.py

import os
from dotenv import load_dotenv

load_dotenv()

API_KEY: str = os.getenv("API_KEY", "")
API_SECRET: str = os.getenv("API_SECRET", "")

if not API_KEY or not API_SECRET:
    raise EnvironmentError(
        "API_KEY and API_SECRET must be set in the .env file."
    )