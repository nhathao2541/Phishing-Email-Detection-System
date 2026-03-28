import imaplib
import email
from email.header import decode_header
import threading
import time
import tkinter as tk
from tkinter import messagebox
import queue
import winsound
from dotenv import load_dotenv
import os
from email_checker_cli import analyze_email_content
import re

# Tải thông tin xác thực từ biến môi trường
load_dotenv()
EMAIL_ACCOUNT = "nhathao220504@gmail.com"
EMAIL_PASSWORD = "cmkoikcrmainzlch"
IMAP_SERVER = "imap.gmail.com"
MAX_EMAILS = int(os.getenv("MAX_EMAILS", 10))  # Số email tối đa mỗi lần quét

popup_queue = queue.Queue()
show_notifications = True  # Biến kiểm soát hiển thị thông báo

TRUSTED_DOMAINS = [
    "@mbbank.com.vn",
    "@vietcombank.com.vn",
    "@techcombank.com.vn",
    # Thêm các domain ngân hàng khác nếu cần
]

def extract_email(sender):
    match = re.search(r'<(.+?)>', sender)
    if match:
        return match.group(1).strip().lower()
    return sender.strip().lower()

def is_trusted_sender(sender):
    print("DEBUG: Đang kiểm tra sender:", sender)
    email = extract_email(sender)
    print("DEBUG: Email đã tách:", email)
    return any(email.endswith(domain) for domain in TRUSTED_DOMAINS)

def clean_subject(subject):
    """Làm sạch tiêu đề email."""
    if not subject:
        return "Không có tiêu đề"
    try:
        decoded_parts = decode_header(subject)
        decoded_subject = ""
        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                decoded_subject += part.decode(encoding if encoding else 'utf-8', errors='ignore')
            else:
                decoded_subject += part
        return decoded_subject
    except Exception as e:
        print(f"❌ Lỗi giải mã tiêu đề: {e}")
        return "Không thể giải mã tiêu đề"

def accept_email(uid, popup):
    """Đánh dấu email là đã đọc."""
    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_ACCOUNT, EMAIL_PASSWORD)
        mail.select("inbox")
        mail.store(uid, '+FLAGS', '\\Seen')
        mail.logout()
        print(f"✅ Email {uid} được đánh dấu đã đọc")
    except Exception as e:
        print(f"❌ Lỗi khi đánh dấu đã đọc: {e}")
    popup.destroy()

def delete_email(uid, popup):
    """Xóa email."""
    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_ACCOUNT, EMAIL_PASSWORD)
        mail.select("inbox")
        mail.store(uid, '+FLAGS', '\\Deleted')
        mail.expunge()
        mail.logout()
        print(f"🗑️ Email {uid} đã được xóa")
    except Exception as e:
        print(f"❌ Lỗi khi xóa email: {e}")
    popup.destroy()

def show_popup(subject, sender, body, uid, root, score, details):
    """Hiển thị popup cảnh báo email nghi vấn giống hình mẫu, có thêm điểm số."""
    if not show_notifications:
        return
    try:
        if not root.winfo_exists():
            return
        popup = tk.Toplevel()
        popup.title("Cảnh báo Email lừa đảo")
        popup.geometry("420x280+600+300")
        popup.attributes("-topmost", True)
        popup.resizable(False, False)
        popup.transient(root)
        popup.grab_set()

        # Header
        header_label = tk.Label(popup, text="\U0001F4E7 Email nghi vấn", font=("Arial", 16, "bold"))
        header_label.pack(pady=(18, 4))

        # Hiển thị điểm số
        score_color = "#e74c3c" if score >= 60 else "#2ecc71"
        score_label = tk.Label(popup, text=f"Điểm đánh giá: {score:.1f}/100", font=("Arial", 11, "bold"), fg=score_color)
        score_label.pack(pady=(0, 6))

        # Thông tin người gửi và tiêu đề (sát nhau)
        from_label = tk.Label(popup, text=f'Từ: {sender}', font=("Arial", 11))
        from_label.pack(anchor='w', padx=30)
        subject_label = tk.Label(popup, text=f'Tiêu đề: {subject}', font=("Arial", 11))
        subject_label.pack(anchor='w', padx=30, pady=(0, 8))

        # Câu hỏi xử lý
        question_label = tk.Label(popup, text="Bạn muốn xử lý như thế nào?", font=("Arial", 12))
        question_label.pack(pady=(10, 10))

        # Nút xử lý
        button_frame = tk.Frame(popup)
        button_frame.pack(pady=5)

        accept_btn = tk.Button(button_frame, text="\u2714 Chấp nhận", width=12, height=2,
                               bg="#2ecc71", fg="white", font=("Arial", 11, "bold"),
                               activebackground="#27ae60", activeforeground="white",
                               relief=tk.FLAT,
                               command=lambda: accept_email(uid, popup))
        accept_btn.grid(row=0, column=0, padx=12)

        delete_btn = tk.Button(button_frame, text="\U0001F5D1 Xóa Email", width=12, height=2,
                               bg="#e74c3c", fg="white", font=("Arial", 11, "bold"),
                               activebackground="#c0392b", activeforeground="white",
                               relief=tk.FLAT,
                               command=lambda: delete_email(uid, popup))
        delete_btn.grid(row=0, column=1, padx=12)

        winsound.Beep(1000, 500)
    except Exception as e:
        print(f"❌ Lỗi khi hiển thị popup: {e}")
        messagebox.showerror("Lỗi", f"Không thể hiển thị thông báo: {e}")

def check_inbox_loop(root):
    """Vòng lặp kiểm tra hộp thư đến."""
    while True:
        mail = None
        try:
            print("🔄 Kết nối IMAP...")
            mail = imaplib.IMAP4_SSL(IMAP_SERVER, timeout=30)
            mail.login(EMAIL_ACCOUNT, EMAIL_PASSWORD)
            mail.select("inbox")

            status, messages = mail.search(None, '(UNSEEN)')
            if status != 'OK':
                raise Exception("Không thể tìm kiếm email chưa đọc")
            email_ids = messages[0].split()
            print(f"📥 Phát hiện {len(email_ids)} email chưa đọc")

            for uid in email_ids[:MAX_EMAILS]:
                try:
                    _, msg_data = mail.fetch(uid, "(RFC822)")
                    for part in msg_data:
                        if isinstance(part, tuple):
                            msg = email.message_from_bytes(part[1])
                            subject = clean_subject(msg["Subject"])
                            from_ = msg.get("From", "Không rõ")

                            body = ""
                            html_body = ""
                            if msg.is_multipart():
                                for p in msg.walk():
                                    if p.get_content_type() == "text/plain":
                                        try:
                                            body = p.get_payload(decode=True).decode(errors="ignore")
                                            break # Ưu tiên text/plain
                                        except:
                                            body = "Không thể giải mã nội dung text/plain"
                                    elif p.get_content_type() == "text/html":
                                         try:
                                            html_body = p.get_payload(decode=True).decode(errors="ignore")
                                         except:
                                            html_body = "Không thể giải mã nội dung text/html"
                                if not body and html_body:
                                    body = html_body
                            else:
                                try:
                                    body = msg.get_payload(decode=True).decode(errors="ignore")
                                except:
                                    body = "Không thể giải mã nội dung"

                            score, details = analyze_email_content(body)
                            if is_trusted_sender(from_):
                                # Nếu là ngân hàng thật, chỉ cảnh báo nếu score >= 90
                                if score >= 90:
                                    popup_queue.put((subject, from_, body, uid, score, details))
                            else:
                                # Bình thường, cảnh báo nếu score >= 60
                                if score >= 60:
                                    popup_queue.put((subject, from_, body, uid, score, details))

                except Exception as e:
                    print(f"❌ Lỗi khi xử lý email {uid}: {e}")
                    continue
        except Exception as e:
            print(f"❌ Lỗi quét email: {e}")
            messagebox.showerror("Lỗi Kết nối", f"Không thể quét hộp thư: {e}")
        finally:
            if mail:
                try:
                    mail.logout()
                except:
                    pass
        time.sleep(30)

def main():
    """Hàm chính để chạy ứng dụng."""
    try:
        root = tk.Tk()
        root.title("Email Scanner")
        root.geometry("400x200+500+200")  # Kích thước cho cửa sổ chính
        root.attributes('-topmost', True)
        root.lift()
        root.focus_force()
        
        # Thiết lập style
        style = {
            'bg': '#f0f0f0',
            'header_bg': '#4a90e2',
            'header_fg': 'white',
            'frame_bg': '#ffffff',
            'text_bg': '#ffffff',
            'button_bg': '#4a90e2',
            'button_fg': 'white',
            'danger_bg': '#e74c3c',
            'success_bg': '#2ecc71',
            'gmail_bg': '#ea4335'
        }
        
        # Frame chính
        main_frame = tk.Frame(root, bg=style['bg'])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Tiêu đề
        tk.Label(main_frame, text="📧 Email Scanner", 
                font=("Arial", 16, "bold"), 
                bg=style['bg']).pack(pady=10)
        
        # Frame cho các nút
        button_frame = tk.Frame(main_frame, bg=style['bg'])
        button_frame.pack(pady=20)
        
        # Nút bật/tắt thông báo
        def toggle_notifications():
            global show_notifications
            show_notifications = not show_notifications
            notification_button.config(
                text="🔔 Bật thông báo" if not show_notifications else "🔕 Tắt thông báo",
                bg='#2ecc71' if show_notifications else '#e74c3c'
            )

        notification_button = tk.Button(button_frame,
                                      text="🔕 Tắt thông báo",
                                      command=toggle_notifications,
                                      bg='#e74c3c',
                                      fg='white',
                                      font=("Arial", 12, "bold"),
                                      width=20, height=2)
        notification_button.pack(pady=10)
        
        # Nút thoát
        exit_button = tk.Button(button_frame,
                              text="❌ Thoát",
                              command=lambda: [root.quit(), root.destroy()],
                              bg='#e74c3c',
                              fg='white',
                              font=("Arial", 12, "bold"),
                              width=20, height=2)
        exit_button.pack(pady=10)
        
        # Chạy vòng lặp kiểm tra email trong background
        threading.Thread(target=check_inbox_loop, args=(root,), daemon=True).start()

        # Xử lý popup queue trên main thread
        def process_queue():
            if not root.winfo_exists():
                return
            try:
                subject, sender, body, uid, score, details = popup_queue.get_nowait()
                show_popup(subject, sender, body, uid, root, score, details)
            except queue.Empty:
                pass
            # Lên lịch chạy lại sau 100ms
            root.after(100, process_queue)

        # Bắt đầu xử lý queue
        process_queue()
        
        # Xử lý sự kiện đóng cửa sổ chính
        root.protocol("WM_DELETE_WINDOW", lambda: [root.quit(), root.destroy()])
        
        # Chạy vòng lặp sự kiện chính của Tkinter
        root.mainloop()
            
    except Exception as e:
        print(f"❌ Lỗi ứng dụng: {e}")
        messagebox.showerror("Lỗi", f"Ứng dụng gặp sự cố: {e}")

if __name__ == "__main__":
    main()
