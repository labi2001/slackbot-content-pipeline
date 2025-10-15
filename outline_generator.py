import requests
import logging
from config import Config

from bs4 import BeautifulSoup
from serpapi import GoogleSearch
from typing import List, Dict

# Get a logger for cleaner output
logger = logging.getLogger(__name__)

def generate_outline_from_cluster(cluster: List[str], serpapi_key: str) -> List[str]:
    """
    Generates a blog post outline based on a cluster of keywords.

    Steps:
      1. Search Google for top results using SerpAPI.
      2. Scrape headings, titles, and meta descriptions from those pages.
      3. Build a structured blog outline (Intro → Sections → Conclusion).

    Args:
        cluster: A list of semantically related keywords.
        serpapi_key: The API key for SerpAPI.

    Returns:
        A list of strings representing the structured outline.
    """
    if not cluster:
        return ["- No keywords in this cluster to generate an outline."]

    # Combine top 3 keywords for a broader search
    query = " OR ".join(cluster[:3])
    logger.info(f"Generating outline for cluster with query: '{query}'")

    # --- 1. Search Google for top results ---
    try:
        search_params = {
            "q": query,
            "api_key": serpapi_key,
            "num": 5
        }
        search = GoogleSearch(search_params)
        results = search.get_dict()
        top_links = [result["link"] for result in results.get("organic_results", [])]
        
        if not top_links:
            return ["- Could not find any top Google results for this keyword."]

    except Exception as e:
        logger.error(f"SerpAPI search failed: {e}")
        return [f"- Error: Could not perform Google search for '{query}'."]

    # --- 2. Scrape headings, titles, and meta descriptions ---
    all_headings = set()
    meta_info = []  # Store (title, description) pairs

    for link in top_links[:3]:  # Limit scraping for speed
        try:
            response = requests.get(link, timeout=10, headers={'User-Agent': 'MyContentBot/1.0'})
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # --- Titles ---
            title = soup.title.string.strip() if soup.title else "No title found"

            # --- Meta descriptions ---
            meta_tag = soup.find("meta", attrs={"name": "description"})
            meta_desc = meta_tag["content"].strip() if meta_tag and meta_tag.get("content") else "No meta description found"
            
            meta_info.append((title, meta_desc))

            # --- Headings ---
            for h in soup.find_all(['h2', 'h3']):
                text = h.get_text(strip=True)
                if len(text.split()) > 2 and len(text) < 100:
                    all_headings.add(text)

        except requests.RequestException as e:
            logger.warning(f"Could not scrape URL {link}: {e}")
            continue

    if not all_headings:
        return ["- Could not extract any relevant headings from top results."]

    # --- 3. Build structured outline ---
    outline = []
    outline.append(f"Primary Keywords: {', '.join(cluster[:3])}")
    outline.append("Introduction: Briefly introduce the topic and its importance.")
    outline.append("---")

    # Add meta info from the top results
    outline.append("Reference Insights:")
    for i, (title, desc) in enumerate(meta_info, start=1):
        outline.append(f"{i}. **{title}** — {desc}")
    outline.append("---")

    # Add sorted unique headings
    outline.extend(sorted(list(all_headings)))
    outline.append("---")
    outline.append("Conclusion: Summarize key points and provide a final takeaway.")

    return outline
