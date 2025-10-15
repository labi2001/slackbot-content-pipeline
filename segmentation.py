"""
Keyword Segmentation Engine

Semantic grouping of keywords. It takes a cleaned list of keywords and uses a combination of dense vector embeddings
and persistent vector database (Supabase with pgvector) to perform
a similarity-search-based clustering algorithm.
"""

import logging
import uuid
import numpy as np
from typing import List, Dict
from huggingface_hub import InferenceClient
from sklearn.preprocessing import normalize
from supabase import Client

from config import Config
from db_client import get_db_client 

# --- Setup ---
logger = logging.getLogger(__name__)

def generate_embeddings(keywords: List[str], hf_client: InferenceClient) -> np.ndarray:
    """
     Generates dense vector embeddings for a list of keywords using the BGE model.

    Args:
        keywords: A list of keyword strings.

    Returns:
        A numpy array of embeddings, or an empty array if an error occurs.
    """
    if not keywords:
        return np.array([])

    # BGE models perform best when given a specific instruction.
    instructed_keywords = [f"Represent this keyword for clustering: {k}" for k in keywords]

    try:
        api_response = hf_client.feature_extraction( 
            model = "BAAI/bge-small-en-v1.5",
            text = instructed_keywords
            )
        embeddings = np.array(api_response)
        
        if embeddings.ndim != 2:
            raise ValueError(f"API returned an unexpected embedding format. Shape: {embeddings.shape}")
        return embeddings

    except Exception as e:
        return np.array([])


def normalize_embeddings(embeddings: np.ndarray) -> np.ndarray:
    """
    Normalizes embeddings to a length of 1, which is required for
    meaningful euclidean distance clustering (as a proxy for cosine similarity).
    """
    return normalize(embeddings, norm='l2', axis=1)


def cluster_keywords_with_pgvector(
    db_client: Client, 
    keywords: List[str], 
    embeddings: np.ndarray, 
    similarity_threshold: float = 0.8
) -> Dict[int, List[str]]:
    
    """
    Stores and clusters keywords in Supabase using pgvector similarity search.

    Args:
        embeddings: The numpy array of keyword embeddings.
        keywords: The original list of keywords.

    Returns:
        A dictionary where keys are cluster IDs and values are lists of keywords.
    """

    if not keywords or embeddings.size == 0:
        return {}

    job_id = str(uuid.uuid4())
    cluster_counter = 0
    clusters: Dict[int, List[str]] = {}

    try:
        # 1. Store all keywords and their embeddings for this specific job.
        records_to_insert = [
            {"job_id": job_id, "keyword": kw, "embedding": emb.tolist()}
            for kw, emb in zip(keywords, embeddings)
        ]
        db_client.table('keyword_embeddings').insert(records_to_insert).execute()
        logger.info(f"Stored {len(records_to_insert)} keywords for job {job_id}")

        # 2. Iteratively find clusters by performing similarity searches.
        while True:
            response = db_client.table('keyword_embeddings').select('keyword, embedding').eq('job_id', job_id).is_('cluster_id', 'NULL').limit(1).execute()
            if not response.data:
                break 

            seed_item = response.data[0]
            query_embedding = seed_item['embedding']

            similar_keywords_response = db_client.rpc('match_vectors', {
                'query_embedding': query_embedding,
                'match_job_id': job_id,
                'match_threshold': 1 - similarity_threshold 
            }).execute()

            if not similar_keywords_response.data:
                current_cluster_keywords = [seed_item['keyword']]
            else:
                current_cluster_keywords = [item['keyword'] for item in similar_keywords_response.data]
            
            # Update cluster_id for all matched keywords
            db_client.table('keyword_embeddings').update({'cluster_id': cluster_counter}).in_('keyword', current_cluster_keywords).eq('job_id', job_id).execute()
            
            clusters[cluster_counter] = current_cluster_keywords
            cluster_counter += 1

    except Exception as e:
        logger.error(f"Error during pgvector clustering for job {job_id}: {e}", exc_info=True)

    return clusters
