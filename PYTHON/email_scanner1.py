import imaplib
import email
from email.header import decode_header
from email_checker_cli1 import analyze_email_content  # File phân tích email của bạn
from plyer import notification
import time

EMAIL_ACCOUNT = "nhathao220504@gmail.com"
EMAIL_PASSWORD = "nhhueoqrvnnxbrso"
IMAP_SERVER = "imap.gmail.com"

def clean_subject(subject):
    """
    Giải mã tiêu đề email nếu bị mã hóa base64 hoặc quoted-printable
    """
    decoded_header, encoding = decode_header(subject)[0]
    if isinstance(decoded_header, bytes):
        decoded_header = decoded_header.decode(encoding if encoding else 'utf-8')
    return decoded_header

def show_notification(subject, sender, score):
    """
    Hiển thị notification trên Windows dùng plyer
    """
    notification.notify(
        title="Email nghi vấn!",
        message=f"Điểm: {score:.1f}/100\nTừ: {sender}\nTiêu đề: {subject}",
        timeout=10  # Thời gian hiện thông báo (giây)
    )
    # Không cần sleep lâu gây delay tổng, bỏ time.sleep() ở đây

def check_inbox():
    """
    Kiểm tra inbox, lấy email chưa đọc, phân tích nội dung, hiển thị cảnh báo nếu cần
    """
    mail = imaplib.IMAP4_SSL(IMAP_SERVER)
    mail.login(EMAIL_ACCOUNT, EMAIL_PASSWORD)
    mail.select("inbox")

    status, messages = mail.search(None, '(UNSEEN)')
    email_ids = messages[0].split()

    print(f"📥 Có {len(email_ids)} email chưa đọc")

    for email_id in email_ids:
        _, msg_data = mail.fetch(email_id, "(RFC822)")
        for response_part in msg_data:
            if isinstance(response_part, tuple):
                msg = email.message_from_bytes(response_part[1])
                subject = clean_subject(msg["Subject"])
                from_ = msg.get("From")
                print(f"\n📧 Email từ: {from_}")
                print(f"📌 Tiêu đề: {subject}")

                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        content_type = part.get_content_type()
                        if content_type == "text/plain":
                            body = part.get_payload(decode=True).decode(errors="ignore")
                            break
                else:
                    body = msg.get_payload(decode=True).decode(errors="ignore")

                score, details = analyze_email_content(body)
                print(f"🔎 Điểm đáng ngờ: {score}/100")
                for d in details:
                    print(f" - {d}")

                if score >= 60:
                    print("⚠️⚠️ CẢNH BÁO: EMAIL LỪA ĐẢO!")
                    show_notification(subject, from_, score)
                else:
                    print("✅ Email an toàn.")

                # Đánh dấu email đã đọc sau khi xử lý
                mail.store(email_id, '+FLAGS', '\\Seen')

    mail.logout()

if __name__ == "__main__":
    while True:
        try:
            check_inbox()
        except Exception as e:
            print(f"Lỗi khi kiểm tra inbox: {e}")
        print("⏳ Đang chờ kiểm tra email mới...")
        time.sleep(10)  # Delay 10 giây trước lần kiểm tra tiếp theo
