import threading, webbrowser, uvicorn
threading.Timer(2, lambda: webbrowser.open("http://127.0.0.1:8765")).start()
uvicorn.run("server:app", host="127.0.0.1", port=8765, log_level="warning")
