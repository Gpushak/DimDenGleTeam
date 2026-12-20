"""Точка входа в приложение складского учёта."""
import customtkinter as ctk

from api_client import ApiClient, ApiError
from database import api_base_url, serial_port
from scale import ScaleMonitor
from ui.main_window import MainWindow


def main():
    from tkinter import simpledialog
    from database import normalize_base_url, set_api_base_url

    root = ctk.CTk()
    root.withdraw()
    url = api_base_url()
    while True:
        try:
            client = ApiClient(normalize_base_url(url), timeout=10.0)
            client.health()
            if url != api_base_url():
                set_api_base_url(url)
            break
        except (ApiError, ValueError, OSError) as error:
            url = simpledialog.askstring(
                "Подключение к складу",
                f"{error}\n\nПроверьте API или укажите другой адрес сервера",
                initialvalue=url, parent=root,
            )
            if url is None:
                root.destroy()
                return

    root.deiconify()
    monitor = ScaleMonitor(client, port=serial_port())
    app = MainWindow(root, client, scale_monitor=monitor)

    # Tk работает только в основном потоке. Вес не требует повторной загрузки склада.
    def display_weight():
        app.refresh_weight()
        root.after(500, display_weight)

    root.after(500, display_weight)
    monitor.start()
    try:
        root.mainloop()
    finally:
        monitor.stop()


if __name__ == '__main__':
    main()