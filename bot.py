"""
bot.py

Slack bot that processes keyword inputs (CSV or direct keyword list),
cleans and deduplicates them, and returns results to the user.
"""

import os
import logging
import requests
from typing import List

from dotenv import load_dotenv
from slack_bolt import App
from huggingface_hub import InferenceClient
from slack_bolt.adapter.socket_mode import SocketModeHandler

from config import Config
from pipeline import process_and_clean_keywords
from segmentation import generate_embeddings, normalize_embeddings, cluster_keywords_with_pgvector
from idea_generator import generate_post_idea
from outline_generator import generate_outline_from_cluster
from report_generator import generate_pdf_report
from email_sender import send_report_email
from notion_service import save_plan_to_notion
from db_client import get_db_client, save_job_to_history, fetch_history_for_user

# --------------------
# Initialization 
# --------------------
load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("content-bot")

app = App(token=Config.SLACK_BOT_TOKEN)
HF_CLIENT = InferenceClient(token=Config.HF_API_TOKEN) 
DB_CLIENT = get_db_client(Config.SUPABASE_URL, Config.SUPABASE_KEY)


# -----------------------
# Business Logic Helper  
# -----------------------
def clean_stage(raw_text: str, source_name: str) -> List[str]:
    """Stage 1 — Clean and deduplicate input keywords."""
    logger.info(f"Cleaning keywords from {source_name}")
    cleaned = process_and_clean_keywords(raw_text, is_csv_input=source_name.lower().endswith(".csv"))
    return cleaned

def clustering_stage(keywords: List[str], hf_client: InferenceClient):
    logger.info("clustering_stage: embedding + normalize + pgvector clustering")
    embeddings = generate_embeddings(keywords, hf_client)
    if embeddings.size == 0:
        return {}
    normalized = normalize_embeddings(embeddings)
    clusters = cluster_keywords_with_pgvector(DB_CLIENT, keywords, normalized)
    return clusters

def content_stage(clusters: dict):
    logger.info("content_stage: generating outlines and post ideas")
    cluster_results = []
    for cluster_id, keywords in sorted(clusters.items()):
        try:
            post_idea = generate_post_idea(keywords, Config.GROQ_API_KEY)
        except Exception as e:
            logger.exception("Post idea generation failed", exc_info=e)
            post_idea = "Could not generate idea."

        try:
            outline = generate_outline_from_cluster(keywords, Config.SERPAPI_KEY)
        except Exception as e:
            logger.exception("Outline generation failed", exc_info=e)
            outline = ["- Could not generate outline."]

        cluster_results.append({
            "cluster_id": cluster_id,
            "keywords": keywords,
            "post_idea": post_idea,
            "outline": outline,
        })

    return cluster_results

def report_stage(results: List[dict], source_name: str, channel_id: str, initial_ts: str):
    """Format and update the Slack message with blocks. Keep message reasonably sized."""
    logger.info("report_stage: formatting Slack message")
    blocks = [
        {"type": "section", "text": {"type": "mrkdwn", "text": f"📊 Content plan for `{source_name}`:"}},
        {"type": "divider"}
    ]

    for idx, cluster in enumerate(results, start=1):
        title = cluster.get("post_idea", "No title")
        keywords_text = ", ".join(cluster.get("keywords", []))
        outline_lines = cluster.get("outline", [])
        
        # limit outline length to avoid huge Slack messages
        outline_preview = outline_lines[:10]
        outline_text = "\n".join(f"• {line}" for line in outline_preview) or "• (no outline found)"

        blocks.append({
            "type": "section",
            "text": {"type": "mrkdwn", "text": f"*{idx}. {title}*\n*Keywords:* `{keywords_text}`"}
        })
        blocks.append({
            "type": "section",
            "text": {"type": "mrkdwn", "text": f"*Suggested Outline:*\n{outline_text}"}
        })
        blocks.append({"type": "divider"})

    # Update the message in Slack (use chat_update so the user sees progress in one thread)
    try:
        app.client.chat_update(channel=channel_id, ts=initial_ts, text="Your content plan is ready!", blocks=blocks)
    except Exception as e:
        logger.exception("Failed to update Slack message with blocks", exc_info=e)
        app.client.chat_postMessage(channel=channel_id, text="Your content plan is ready! (But failed to show blocks.)")

def finalize_and_send_report(report_data, raw_keywords, channel_id, say, user_email=None):
    """
    Generates a PDF report from report_data, uploads to Slack, and optionally emails it.
    """
    report_filename = "content_strategy_report.pdf"
    
    try:
        # --- Generate PDF ---
        generate_pdf_report(report_data, raw_keywords, report_filename)
        
        # --- Upload to Slack ---
        say(f" Your content strategy report is ready. Uploading now...")
        app.client.files_upload_v2(
            channel=channel_id,
            file=report_filename,
            initial_comment="Here is your full content strategy report! 🚀",
            title="Content Strategy Report"
        )
        
        # --- Optional: Send via Email ---
        if user_email and Config.SEND_GRID_API_KEY:
            send_success = send_report_email(
                sendgrid_api_key=Config.SEND_GRID_API_KEY,
                to_email=user_email,
                report_filename=report_filename
            )
            if send_success:
                say(f"Report also sent to {user_email}")
            else:
                say(f"Failed to send report via email to {user_email}")
                
    except Exception as e:
        logger.error(f"Error in finalizing report: {e}", exc_info=True)
        say(f"An error occurred while generating or sending the report: {e}")
        
    finally:
        if os.path.exists(report_filename):
            os.remove(report_filename)

# ----------------------
# Orchestrator (keeps high-level flow)
# ----------------------
def process_keywords_and_respond(raw_text: str, channel_id: str, say, hf_client: InferenceClient, source_name: str = "keyword list"):
    """
    Orchestrator updated to use the latest pipeline function names and signatures.
    Posts initial message using chat_postMessage to capture ts, then updates.
    """
    # 1) Post initial message and capture ts for updates
    try:
        init_resp = app.client.chat_postMessage(
            channel=channel_id,
            text=f"Received `{source_name}` — starting processing. I will post updates here."
        )
        initial_ts = init_resp.get("ts")
    except Exception as e:
        logger.exception("Could not post initial message to Slack", exc_info=e)
        say("Sorry, I couldn't start the job in this channel. Try again later.")
        return

    try:
        # Stage 1: Clean
        app.client.chat_update(channel=channel_id, ts=initial_ts, text="Cleaning & deduplicating keywords...")
        cleaned = clean_stage(raw_text, source_name)
        if not cleaned:
            app.client.chat_update(channel=channel_id, ts=initial_ts, text="⚠️ No valid keywords found in the input.")
            return

        # Stage 2: Cluster
        app.client.chat_update(channel=channel_id, ts=initial_ts, text=f"Generating embeddings and grouping {len(cleaned)} keywords...")
        clusters = clustering_stage(cleaned, hf_client)
        if not clusters:
            app.client.chat_update(channel=channel_id, ts=initial_ts, text="⚠️ Clustering failed or returned no groups.")
            return

        app.client.chat_update(channel=channel_id, ts=initial_ts, text=f"✅ Created {len(clusters)} group(s). Generating outlines and post ideas...")

        # Stage 3: Content
        results = content_stage(clusters)

        # Stage 4: Report (Slack)
        report_stage(results, source_name, channel_id, initial_ts)

        # Optional: Save results & history
        try:
            if DB_CLIENT:
                save_job_to_history(DB_CLIENT, {
                    "source_name": source_name,
                    "num_keywords": len(cleaned),
                    "num_clusters": len(clusters),
                })
        except Exception:
            logger.exception("Failed to save job history", exc_info=True)

        # Prepare report_data for PDF/Notion/email
        report_data = []
        cluster_id_counter = 1
        for cluster_id, keywords_in_cluster in sorted(clusters.items()):
            post_idea = generate_post_idea(keywords_in_cluster, Config.GROQ_API_KEY)
            outline = generate_outline_from_cluster(keywords_in_cluster, Config.SERPAPI_KEY)
            
            cluster_title = f"{cluster_id_counter}. Cluster: {keywords_in_cluster[0].title()}" if cluster_id != -1 else "Miscellaneous Keywords (Outliers)"
            
            report_data.append({
                "cluster_title": cluster_title,
                "keywords": keywords_in_cluster,
                "post_idea": post_idea,
                "outline": outline
            })
            
            cluster_id_counter += 1

        # --- Generate/upload PDF and optionally email ---
        finalize_and_send_report(report_data, cleaned_keywords, channel_id, say, user_email=None)


        # Optional: Notion save
        try:
            if Config.NOTION_TOKEN and Config.NOTION_DATABASE_ID:
                save_plan_to_notion(results, Config.NOTION_TOKEN, Config.NOTION_DATABASE_ID)
        except Exception:
            logger.exception("Failed to save to Notion", exc_info=True)

    except Exception as e:
        logger.exception("Error during processing pipeline", exc_info=e)
        # update Slack with final error message
        try:
            app.client.chat_update(channel=channel_id, ts=initial_ts, text=f"❌ Processing failed: {e}")
        except Exception:
            say(f"Processing failed: {e}")


# ----------------------
# Slack handlers
# ----------------------
@app.command("/generate-content")
def handle_command(ack, body, say):
    ack()
    raw_text = body.get("text", "")
    if not raw_text.strip():
        say("Please provide a list of keywords or upload a CSV file.")
        return

    process_keywords_and_respond(
        raw_text=raw_text,
        channel_id=body["channel_id"],
        say=say,
        hf_client=HF_CLIENT,
        source_name="direct keyword list",
    )

@app.event("file_shared")
def handle_file_shared(event, say):
    file_id = event["file_id"]
    file_info = app.client.files_info(file=file_id).get("file")
    if not (file_info and file_info.get("filetype") == "csv"):
        return

    url = file_info["url_private_download"]
    headers = {"Authorization": f"Bearer {Config.SLACK_BOT_TOKEN}"}
    try:
        rsp = requests.get(url, headers=headers, timeout=15)
        rsp.raise_for_status()
        process_keywords_and_respond(
            raw_text=rsp.text,
            channel_id=event["channel_id"],
            say=say,
            hf_client=HF_CLIENT,
            source_name=file_info.get("name", "CSV file"),
        )
    except Exception as e:
        logger.exception("Failed to download/process uploaded file", exc_info=e)
        say("Sorry, I couldn't download that file. Try again.")

@app.command("/history")
def handle_history_command(ack, body, say):
    ack()
    user_id = body.get("user_id")
    if not DB_CLIENT:
        say("History service is unavailable.")
        return
    
    records = fetch_history_for_user(DB_CLIENT, user_id)
    if not records:
        say("No history available.")
        return

    blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "*Your recent jobs:*"}}]
    for record in records:
        ts = record.get("created_at")
        ts = ts.split("T")[0] if ts else "N/A"

        source_name = record.get("source_name", "Unknown")
        num_clusters = record.get("num_clusters", "N/A")

        blocks.append({"type": "divider"})
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Date:* {ts}\n *Source:* `{source_name}`\n *Clusters Generated:* {num_clusters}"
            }
        })
    
    say(blocks=blocks)

# ----------------------
# Entry point
# ----------------------
if __name__ == "__main__":
    logger.info("Starting Slack bot (Socket Mode)...")
    handler = SocketModeHandler(app, Config.SLACK_APP_TOKEN)
    handler.start()