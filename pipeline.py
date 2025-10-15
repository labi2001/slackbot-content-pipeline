"""
Keyword Processing Pipeline

Provides a function for parsing and cleaning keyword data. Designed to be the single entry point for processing raw keyword strings,
automatically detecting the input format (CSV or newline-separated list), and applying a series of normalization and cleaning steps.
"""

import csv
import io
import logging
from typing import List


# --- Configure logging for optional debugging ---
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

def _clean_single_keyword(keyword: str) -> str:
    """
    Clean and normalize a single keyword string.
    """

    # 1. Strip leading/trailing whitespace
    k = keyword.strip()
    
    # 2. Remove leading/trailing quote marks if they exist on both ends
    if len(k) > 1 and k.startswith(('"', "'")) and k.endswith(('"', "'")):
        k = k[1:-1]
    
    # 3. Strip whitespace again and convert to lowercase for final output
    return k.strip().lower()

def process_and_clean_keywords(raw_input_string: str) -> List[str]:
    """
    Parses and cleans keywords from a raw string, attempting to auto-detect the format.

    Function handles:
    - Parse comma-containing input as a CSV.
    - Falling back to newline-separated parsing if CSV fails or no commas are present.
    - Cleaning and normalization of each keyword (trimming, lowercasing, quote removal).
    - Deduplication of the final list.

    Args:
        raw_input_string: The raw keyword input as a multiline string.

    Returns:
        A sorted, deduplicated list of cleaned keywords.
    """

    raw_keywords: List[str] = []

    # Detect CSV-like structure
    looks_like_csv = (
        ',' in raw_input_string
        and (
            '\n' in raw_input_string
            or '"' in raw_input_string
            or "'" in raw_input_string
        )
    )

    if looks_like_csv:
        try:
            reader = csv.reader(io.StringIO(raw_input_string.strip()))
            all_rows = list(reader)

            if not all_rows:
                return []

            # Detect and skip a header row
            if len(all_rows) > 1 and "keyword" in "".join(all_rows[0]).lower():
                rows_to_process = all_rows[1:]
            else:
                rows_to_process = all_rows

            # Collect all non-empty cells from all rows
            for row in rows_to_process:
                for cell in row:
                    if cell.strip():
                        raw_keywords.append(cell)

        except (csv.Error, IndexError):
            logger.debug("Falling back to newline parsing due to CSV parsing error.")
            raw_keywords = raw_input_string.strip().splitlines()
    
    else:
        raw_keywords = raw_input_string.strip().splitlines()

    # Clean and deduplicate
    cleaned_keywords: set[str] = set()
    for kw in raw_keywords:
        cleaned_kw = _clean_single_keyword(kw)
        if cleaned_kw:
            cleaned_keywords.add(cleaned_kw)

    logger.debug(f"Processed {len(cleaned_keywords)} unique keywords.")

    return sorted(cleaned_keywords)

