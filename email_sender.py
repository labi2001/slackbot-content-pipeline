import os
import base64
import logging
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition
from config import Config

logger = logging.getLogger(__name__)

def _compose_email_body(filename: str) -> str:
    return f"""
    <html>
        <body style="font-family:Arial, sans-serif; line-height:1.5;">
            <h2 style="color:#2E86C1;">Content Strategy Report</h2>
            <p>Hi there,</p>
            <p>Thank you for using the Content Bot. Your report <strong>{filename}</strong> is attached.</p>
            <p>Best regards,<br><strong>The Content Bot</strong></p>
        </body>
    </html>
    """

def send_report_email(sendgrid_api_key: str, to_email: str, report_filename: str) -> bool:
    """
    Sends the generated PDF report to a user via SendGrid.
    """
    sendgrid_api_key = sendgrid_api_key or Config.SEND_GRID_API_KEY
    if not sendgrid_api_key:
        logger.error("SendGrid API key not provided.")
        return False

    if not to_email or "@" not in to_email:
        logger.error(f"Invalid recipient email: {to_email}")
        return False

    if not os.path.exists(report_filename):
        logger.error(f"Attachment file not found: {report_filename}")
        return False

    from_email = "marthaomolabi@gmail.com"
    subject = "Your Content Strategy Report is Ready!"
    html_content = _compose_email_body(report_filename)

    message = Mail(
        from_email=from_email,
        to_emails=to_email,
        subject=subject,
        html_content=html_content,
    )

    try:
        with open(report_filename, "rb") as f:
            encoded_file = base64.b64encode(f.read()).decode()

        attachment = Attachment(
            FileContent(encoded_file),
            FileName(os.path.basename(report_filename)),
            FileType("application/pdf"),
            Disposition("attachment"),
        )
        message.attachment = attachment

        sg = SendGridAPIClient(sendgrid_api_key)
        response = sg.send(message)

        if 200 <= response.status_code < 300:
            logger.info(f"Email sent successfully to {to_email}")
            return True
        else:
            logger.error(f"SendGrid Error: {response.status_code} - {response.body}")
            logger.debug(f"Headers: {response.headers}")
            return False

    except Exception as e:
        logger.error(f"Error while sending email: {e}", exc_info=True)
        return False

