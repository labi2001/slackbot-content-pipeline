import logging
from groq import Groq
from typing import List

# Import your Config class for testing
from config import Config

# --- Basic logging setup ---
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(name)s:%(message)s')
logger = logging.getLogger(__name__)

def generate_post_idea(cluster: List[str], groq_api_key: str, tone: str = "engaging") -> str:
    """
    Generates a single, creative blog post idea for a given keyword cluster using the Groq LLM.
    """
    if not cluster:
        return "No keywords provided to generate an idea."

    try:
        client = Groq(api_key=groq_api_key)
        
        keyword_string = ", ".join(cluster)
        logger.info(f"Generating blog post idea for keywords: {keyword_string}")

        system_prompt = (
            "You are a creative content strategist. Generate one catchy and relevant blog post title "
            f"in a {tone} tone based on the following keywords. "
            "The title should be compelling, accurately reflect the keywords, and feel natural for readers. "
            "Do not add explanations or quotation marks—return only the title text."
        )

        chat_completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Keywords: {keyword_string}"},
            ],
            temperature=0.7,
            max_tokens=50,
        )

        idea = (
            chat_completion.choices[0].message.content
            if chat_completion.choices and chat_completion.choices[0].message.content
            else "No idea generated."
        )

        return idea.strip().strip('"')

    except Exception as e:
        logger.error(f"Groq API call failed: {e}", exc_info=True)
        return "Error: Could not generate a post idea."