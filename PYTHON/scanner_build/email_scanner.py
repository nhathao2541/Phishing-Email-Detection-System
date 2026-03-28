import imaplib
import email
from email.header import decode_header
import threading
import time
import tkinter as tk
from tkinter import messagebox
from email_checker_cli import analyze_email_content

# Thông tin tài khoản Gmail
EMAIL_ACCOUNT = "nhathao220504@gmail.com"
EMAIL_PASSWORD = "cmkoikcrmainzlch"
IMAP_SERVER = "imap.gmail.com"

def clean_subject(subject):
    decoded_header, encoding = decode_header(subject)[0]
    if isinstance(decoded_header, bytes):
        decoded_header = decoded_header.decode(encoding if encoding else 'utf-8')
    return decoded_header

def show_popup(subject, sender, body, uid, mail):
    def accept_email():
        mail.store(uid, '+FLAGS', '\\Seen')  # Đánh dấu đã đọc
        root.destroy()

    def delete_email():
        mail.store(uid, '+FLAGS', '\\Deleted')
        mail.expunge()
        root.destroy()

    root = tk.Tk()
    root.title("Cảnh báo Email lừa đảo")
    root.geometry("400x300+1100+100")  # Vị trí góc phải
    root.attributes("-topmost", True)  # Luôn nằm trên
    root.resizable(False, False)

    tk.Label(root, text="📧 Email nghi vấn", font=("Arial", 14, "bold")).pack(pady=5)
    tk.Label(root, text=f"Từ: {sender}", wraplength=380).pack()
    tk.Label(root, text=f"Tiêu đề: {subject}", wraplength=380).pack()

    tk.Label(root, text="Bạn muốn xử lý như thế nào?", font=("Arial", 12)).pack(pady=10)
    tk.Button(root, text="✅ Chấp nhận", command=accept_email, bg="green", fg="white", width=15).pack(pady=5)
    tk.Button(root, text="🗑️ Xóa Email", command=delete_email, bg="red", fg="white", width=15).pack(pady=5)

    root.mainloop()

def check_inbox_loop():
    while True:
        try:
            mail = imaplib.IMAP4_SSL(IMAP_SERVER)
            mail.login(EMAIL_ACCOUNT, EMAIL_PASSWORD)
            mail.select("inbox")

            status, messages = mail.search(None, '(UNSEEN)')
            email_ids = messages[0].split()

            for uid in email_ids:
                _, msg_data = mail.fetch(uid, "(RFC822)")
                for part in msg_data:
                    if isinstance(part, tuple):
                        msg = email.message_from_bytes(part[1])
                        subject = clean_subject(msg["Subject"])
                        from_ = msg.get("From")

                        body = ""
                        if msg.is_multipart():
                            for p in msg.walk():
                                if p.get_content_type() == "text/plain":
                                    body = p.get_payload(decode=True).decode(errors="ignore")
                                    break
                        else:
                            body = msg.get_payload(decode=True).decode(errors="ignore")

                        score, details = analyze_email_content(body)

                        if score >= 60:
                            print(f"⚠️ Email lừa đảo từ {from_} - điểm {score}")
                            threading.Thread(target=show_popup, args=(subject, from_, body, uid, mail)).start()

            mail.logout()
        except Exception as e:
            print("Lỗi khi quét email:", e)

        time.sleep(30)  # Quét mỗi 30 giây

if __name__ == "__main__":
    check_inbox_loop()
