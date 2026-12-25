import threading
import webbrowser

import uvicorn

URL = "http://127.0.0.1:8000/auth.html"

if __name__ == "__main__":
    threading.Timer(2, webbrowser.open, [URL]).start()
    print("SmartSpend dang chay tai", URL, "(Ctrl+C de dung)")
    uvicorn.run("backend.app:app", host="127.0.0.1", port=8000)
