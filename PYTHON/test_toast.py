from plyer import notification
import time

def show_notification():
    notification.notify(
        title="Test Title",
        message="Test notification content",
        timeout=5
    )
    # Plyer không có hàm notification_active, nên không cần vòng đợi
    time.sleep(5)  # Đợi 5s để notification hiện đủ lâu

if __name__ == "__main__":
    show_notification()
    print("Notification finished")
