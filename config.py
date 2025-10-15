"""
Configuration loader for the Content Pipeline Slackbot.

Loads all necessary environment variables from a .env file into a centralized Config class. 
It includes validation to ensure that all required secrets and keys are present before the application starts,
preventing runtime errors due to missing configuration.
"""

import os
from dotenv import load_dotenv

# Load environment variables from the root .env file
load_dotenv()

class Config:
    """
    A central class to hold all application configuration variables. 
    """
    # Slack Tokens
    SLACK_BOT_TOKEN: str | None = os.getenv("SLACK_BOT_TOKEN")
    SLACK_APP_TOKEN: str | None = os.getenv("SLACK_APP_TOKEN")

    # Service API Keys
    HF_API_TOKEN: str | None = os.getenv("HF_API_TOKEN")
    SERPAPI_KEY: str | None = os.getenv("SERPAPI_KEY")
    GROQ_API_KEY: str | None = os.getenv("GROQ_API_KEY")
    SEND_GRID_API_KEY: str | None = os.getenv("SEND_GRID_API_KEY")

    # Notion Credentials
    NOTION_TOKEN: str | None = os.getenv("NOTION_TOKEN")
    NOTION_DATABASE_ID: str | None = os.getenv("NOTION_DATABASE_ID")
    
    # Supabase Credentials
    SUPABASE_URL: str | None = os.getenv("SUPABASE_URL")
    SUPABASE_KEY: str | None = os.getenv("SUPABASE_KEY")

    @staticmethod
    def validate_all() -> None:
        """
        Validates that all required environment variables are set.
        Raises a ValueError if any required variable is missing.
        """
        required_vars = {
            "Slack Bot Token": Config.SLACK_BOT_TOKEN,
            "Slack App Token": Config.SLACK_APP_TOKEN,
            "Hugging Face API Token": Config.HF_API_TOKEN,
            "SerpAPI Key": Config.SERPAPI_KEY,
            "Groq API Key": Config.GROQ_API_KEY,
            "SendGrid API Key": Config.SEND_GRID_API_KEY,
            "Notion Token": Config.NOTION_TOKEN,
            "Notion Database ID": Config.NOTION_DATABASE_ID,
            "Supabase URL": Config.SUPABASE_URL,
            "Supabase Key": Config.SUPABASE_KEY,
        }

        missing_vars = [name for name, value in required_vars.items() if not value]

        if missing_vars:
            raise ValueError(
                f"Missing required environment variables: {', '.join(missing_vars)}"
            )
        

