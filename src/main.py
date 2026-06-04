import logging
import smtplib
import os
from email.message import EmailMessage

import psycopg2

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

logger = logging.getLogger(__name__)

# Database connection

DB_CONFIG = {
    'host': os.environ.get('DATABASE_HOST', 'postgres'),
    'port': int(os.environ.get('DATABASE_PORT', '5432')),
    'user': os.environ.get('DATABASE_USER', 'postgres'),
    'password': os.environ.get('DATABASE_PASSWORD', 'postgres'),
}

conn_auth = psycopg2.connect(dbname='trollsystem-auth', **DB_CONFIG)
conn_trolls = psycopg2.connect(dbname='trollsystem-trolls', **DB_CONFIG)
conn_news = psycopg2.connect(dbname='trollsystem-news', **DB_CONFIG)

# E-Mail handling

EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'true').lower() in ['true', 'y', 'yes']
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587'))
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'mail.example.com')
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', 'example@example.com')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', 'SuperSecurePassword!')
EMAIL_FROM = os.environ.get('EMAIL_FROM', 'example@example.com')

def send_email(to_email, subject, body):
    msg = EmailMessage()
    msg["From"] = EMAIL_FROM
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP_SSL(EMAIL_HOST, EMAIL_PORT) as smtp:
        smtp.login(EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)
        smtp.send_message(msg)

# Recipient table creation

def get_recipients():
    recipients = {}
    with conn_auth.cursor() as cur:
        cur.execute('SELECT email, troll FROM users')
        for user in cur.fetchall():
            recipients[user[1]] = user[0]

    with conn_trolls.cursor() as cur:
        cur.execute('SELECT id FROM trolls where allow_notifications = false')
        for troll in cur.fetchall():
            recipients.pop(troll[0], None)
            recipients[troll[1]] = troll[0]

    return recipients.keys()


# News mail text

def get_mail():
    with conn_news.cursor() as cur:
        cur.execute('SELECT news_subject, news_body, news_id FROM newsbodies where news_id = (SELECT id FROM news where zz_manual_mail_sent = false ORDER BY created ASC LIMIT 1)')
        return cur.fetchone()

# Main function

def main():
    try:
        try:
            mail_subject, mail_text, news_id = get_mail()
        except TypeError:
            logger.info('No new news to send')
            return

        logger.info(f'Sending mail for news {news_id}')

        recipients = get_recipients()

        logger.info(f'Sending news notification to {len(recipients)} recipients')

        for recipient in recipients:
            send_email(
                recipient,
                subject=f'GPN24 Trollsystem - {mail_subject}',
                body=mail_text,
            )

        with conn_news.cursor() as cur:
            cur.execute('UPDATE news SET zz_manual_mail_sent = true WHERE id = %s', (news_id,))

    finally:
        conn_auth.close()
        conn_trolls.close()
        conn_news.close()

if __name__ == "__main__":
    main()

