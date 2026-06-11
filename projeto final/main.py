from chatbot import request
import threading
import time
import keyboard

vezes_iniciadas = 0
_lock = threading.Lock()

def _run_request(count):
    try:
        resp = request()
        try:
            content = resp.choices[0].message.content
        except Exception:
            content = str(resp)
        print(f"[#{count}] resposta: {content}")
    except Exception as e:
        print(f"[#{count}] Erro: {e}")

def on_hotkey():
    global vezes_iniciadas
    with _lock:
        vezes_iniciadas += 1
        count = vezes_iniciadas
    threading.Thread(target=_run_request, args=(count,), daemon=True).start()

if __name__ == "__main__":
    print("Pressione Ctrl+Alt+C para reiniciar o chatbot e incrementar o contador.")
    keyboard.add_hotkey('ctrl+alt+c', on_hotkey)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Saindo...")