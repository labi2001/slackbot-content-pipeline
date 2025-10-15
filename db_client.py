


import logging
from supabase import create_client, Client
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

def get_db_client(supabase_url: str, supabase_key: str) -> Client:
    return create_client(supabase_url, supabase_key)

def save_job_to_history(db_client: Client, user_id: str, source_name: str, num_clusters: int):
    try:
        data, count = db_client.table('job_history').insert({
            "user_id": user_id,
            "source_name": source_name,
            "num_clusters": num_clusters
        }).execute()
        logger.info(f"Saved job to history for user {user_id}")
    except Exception as e:
        logger.error(f"Failed to save job history to Supabase: {e}", exc_info=True)

def fetch_history_for_user(db_client: Client, user_id: str, limit: int = 5) -> List[Dict[str, Any]]:
    try:
        response = db_client.table('job_history') \
            .select('*') \
            .eq('user_id', user_id) \
            .order('created_at', desc=True) \
            .limit(limit) \
            .execute()
        return response.data 
    except Exception as e:
        logger.error(f"Failed to fetch history from Supabase: {e}", exc_info=True)
        return []
    

    
