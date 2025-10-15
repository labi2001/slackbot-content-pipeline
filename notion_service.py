# in notion_client.py
import logging
from notion_client import Client
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

def save_plan_to_notion(report_data: List[Dict[str, Any]], notion_token: str, database_id: str):
    """
    Saves the generated content plan to a Notion database.
    """
    try:
        notion = Client(auth=notion_token)
        
        for item in report_data:
            keywords_text = ", ".join(item['keywords'])
            outline_text = "\n".join(item['outline'])

            notion.pages.create(
                parent={"database_id": database_id},
                properties={
                    "Cluster Title": {"title": [{"text": {"content": item["cluster_title"]}}]},
                    "Post Idea": {"rich_text": [{"text": {"content": item["post_idea"]}}]},
                    "Keywords": {"rich_text": [{"text": {"content": keywords_text}}]},
                    "Outline": {"rich_text": [{"text": {"content": outline_text}}]},
                }
            )
        logger.info(f"Successfully saved {len(report_data)} items to Notion.")
        return True
    except Exception as e:
        logger.error(f"Failed to save to Notion: {e}", exc_info=True)
        return False