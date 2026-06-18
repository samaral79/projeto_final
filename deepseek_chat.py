import os
import threading
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import tkinter as tk
from tkinter import scrolledtext
from openai import OpenAI


# ── Constantes de encriptação ─────────────────────────────────────────────────
# Estes valores foram gerados automaticamente — não os alteres manualmente
# A SALT é usada para derivar a chave de encriptação a partir da chave de acesso
# A API key está encriptada e só pode ser desencriptada com a chave de acesso correta
SALT = base64.b64decode("0uIDbZYPpaZSLJZaeQHrXQ==")
ENCRYPTED_API_KEY = b"gAAAAABqNCiWhmn4FdxEOEcPIZfg9cFywKP7Xr5GX_X-RL5uMUazNgswzx8lD3_1L0DyOOlEkO5CkxajtdzaFXVZpXkqB5Ccy10E5PrvLF4bIFHtNLFx0WmvOXVLcbx7FwLCDL4ef1ZL"


# ── Desencriptação ────────────────────────────────────────────────────────────

def decrypt_api_key(access_key: str) -> str | None:
    """
    Tenta desencriptar a chave API usando a chave de acesso fornecida pelo utilizador.
    - Usa PBKDF2 para derivar uma chave de encriptação forte a partir da chave de acesso
    - Usa Fernet (AES-128) para desencriptar
    - Devolve None se a chave de acesso estiver errada (a desencriptação falha)
    """
    try:
        # Deriva uma chave de encriptação a partir da chave de acesso + salt
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=SALT,
            iterations=100000,  # número de iterações — mais iterações = mais seguro mas mais lento
        )
        key = base64.urlsafe_b64encode(kdf.derive(access_key.encode()))
        f = Fernet(key)

        # Tenta desencriptar — lança exceção se a chave de acesso for errada
        return f.decrypt(ENCRYPTED_API_KEY).decode()
    except Exception:
        return None  # chave de acesso errada


# ── Lógica da API ─────────────────────────────────────────────────────────────

def request(user_message: str, api_key: str) -> str:
    """Envia a mensagem à API do DeepSeek e devolve a resposta em texto."""

    # Cria o cliente OpenAI apontado para o endpoint do DeepSeek
    # A api_key já foi desencriptada em memória — nunca é guardada em disco
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com"
    )

    # Faz o pedido ao modelo com a mensagem do utilizador
    response = client.chat.completions.create(
        model="deepseek-v4-pro",
        messages=[
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": user_message},
        ],
        stream=False,           # espera pela resposta completa antes de devolver
        reasoning_effort="high",
        extra_body={"thinking": {"type": "enabled"}}
    )

    return response.choices[0].message.content


# ── Aplicação principal ───────────────────────────────────────────────────────

class App:
    """
    Classe principal que gere toda a interface gráfica.
    Fluxo: ecrã de login → validação da chave de acesso → ecrã de chat
    """

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("DeepSeek Chat")
        self.root.geometry("460x340")   # janela mais pequena para o ecrã de login
        self.root.configure(bg="#1e1e2e")
        self.root.resizable(False, False)

        self.api_key: str | None = None  # só é preenchida após login bem-sucedido

        self.show_login()  # começa sempre pelo ecrã de identificação

    # ── Ecrã de login ─────────────────────────────────────────────────────────

    def show_login(self):
        """Constrói e mostra o ecrã de identificação centrado na janela."""

        self.login_frame = tk.Frame(self.root, bg="#1e1e2e")
        self.login_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        # Ícone + título
        tk.Label(
            self.login_frame,
            text="🔐  DeepSeek Chat",
            font=("Helvetica", 22, "bold"),
            bg="#1e1e2e",
            fg="#cdd6f4",
        ).pack(pady=(0, 6))

        # Subtítulo descritivo
        tk.Label(
            self.login_frame,
            text="Introduz a tua chave de acesso para continuar",
            font=("Helvetica", 10),
            bg="#1e1e2e",
            fg="#6c7086",
        ).pack(pady=(0, 22))

        # Campo de chave de acesso — show="•" mascara os caracteres como uma password
        self.key_entry = tk.Entry(
            self.login_frame,
            font=("Helvetica", 13),
            bg="#313244",
            fg="#cdd6f4",
            insertbackground="white",
            relief=tk.FLAT,
            bd=8,
            width=26,
            show="•",
        )
        self.key_entry.pack(pady=(0, 6))
        self.key_entry.bind("<Return>", lambda e: self.try_login())  # Enter valida
        self.key_entry.focus()

        # Label de erro — começa vazia, aparece só se a chave estiver errada
        self.error_label = tk.Label(
            self.login_frame,
            text="",
            font=("Helvetica", 10),
            bg="#1e1e2e",
            fg="#f38ba8",  # vermelho suave (Catppuccin)
        )
        self.error_label.pack(pady=(0, 14))

        # Botão de entrada
        self.login_btn = tk.Button(
            self.login_frame,
            text="Entrar",
            command=self.try_login,
            font=("Helvetica", 11, "bold"),
            bg="#89b4fa",
            fg="#1e1e2e",
            activebackground="#74c7ec",
            relief=tk.FLAT,
            padx=32,
            pady=8,
            cursor="hand2",
        )
        self.login_btn.pack()

    def try_login(self):
        """
        Valida a chave de acesso numa thread separada para não bloquear a UI.
        Se a chave estiver correta, desencripta a API key e avança para o chat.
        """
        access_key = self.key_entry.get().strip()

        if not access_key:
            self.error_label.config(text="⚠️  Introduz uma chave de acesso.")
            return

        # Desativa o botão enquanto verifica para evitar cliques múltiplos
        self.login_btn.config(state=tk.DISABLED, text="A verificar...")
        self.error_label.config(text="")

        def check():
            decrypted = decrypt_api_key(access_key)

            if decrypted:
                # Chave correta — guarda a API key em memória e abre o chat
                self.api_key = decrypted
                # root.after() garante que a mudança de ecrã corre na thread principal do tkinter
                self.root.after(0, self.show_chat)
            else:
                # Chave errada — mostra erro e limpa o campo
                self.root.after(0, lambda: self.error_label.config(text="❌  Chave de acesso incorreta."))
                self.root.after(0, lambda: self.login_btn.config(state=tk.NORMAL, text="Entrar"))
                self.root.after(0, lambda: self.key_entry.delete(0, tk.END))

        threading.Thread(target=check, daemon=True).start()

    # ── Ecrã de chat ──────────────────────────────────────────────────────────

    def show_chat(self):
        """Remove o ecrã de login, redimensiona a janela e constrói a interface de chat."""

        self.login_frame.destroy()             # remove o ecrã de login
        self.root.geometry("720x520")          # expande a janela para o chat
        self.root.resizable(True, True)        # permite redimensionar no chat

        # ── Área de conversa ─────────────────────────────────────────────────
        # ScrolledText = caixa de texto com barra de scroll incluída
        # state=DISABLED impede o utilizador de editar o histórico diretamente
        self.chat_display = scrolledtext.ScrolledText(
            self.root,
            state=tk.DISABLED,
            wrap=tk.WORD,           # quebra linha por palavra (não a meio)
            font=("Helvetica", 11),
            bg="#2e2e3e",
            fg="#cdd6f4",
            insertbackground="white",
            relief=tk.FLAT,
            padx=12,
            pady=10,
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        # ── Frame de input (campo de texto + botão) ──────────────────────────
        input_frame = tk.Frame(self.root, bg="#1e1e2e")
        input_frame.pack(fill=tk.X, padx=12, pady=(0, 12))

        self.entry = tk.Entry(
            input_frame,
            font=("Helvetica", 11),
            bg="#313244",
            fg="#cdd6f4",
            insertbackground="white",
            relief=tk.FLAT,
            bd=6,
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.entry.bind("<Return>", lambda e: self.send_message())  # Enter envia
        self.entry.focus()

        self.send_btn = tk.Button(
            input_frame,
            text="Enviar",
            command=self.send_message,
            font=("Helvetica", 11, "bold"),
            bg="#89b4fa",
            fg="#1e1e2e",
            activebackground="#74c7ec",
            relief=tk.FLAT,
            padx=14,
            pady=6,
            cursor="hand2",
        )
        self.send_btn.pack(side=tk.RIGHT)

    def send_message(self):
        """
        Lê o input do utilizador, mostra-o no chat e lança a chamada à API
        numa thread separada para não bloquear a interface gráfica.
        """
        user_input = self.entry.get().strip()
        if not user_input:
            return

        # Ativa o widget, insere a mensagem do utilizador e desativa novamente
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, f"Tu:       {user_input}\n\n")
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)  # scroll automático para o fim

        self.entry.delete(0, tk.END)                                      # limpa o campo
        self.send_btn.config(state=tk.DISABLED, text="A aguardar...")     # desativa botão

        def fetch():
            """Corre na thread secundária — chama a API e atualiza a UI quando termina."""
            try:
                # Passa a API key desencriptada (que está só em memória)
                reply = request(user_input, self.api_key)

                self.chat_display.config(state=tk.NORMAL)
                self.chat_display.insert(tk.END, f"DeepSeek: {reply}\n\n")
                self.chat_display.config(state=tk.DISABLED)
                self.chat_display.see(tk.END)

            except Exception as e:
                # Se algo correr mal mostra o erro no chat
                self.chat_display.config(state=tk.NORMAL)
                self.chat_display.insert(tk.END, f"Erro: {e}\n\n")
                self.chat_display.config(state=tk.DISABLED)

            finally:
                # Reativa sempre o botão, mesmo que tenha ocorrido um erro
                self.send_btn.config(state=tk.NORMAL, text="Enviar")

        # Lança a chamada à API numa thread separada — UI fica sempre responsiva
        # daemon=True garante que a thread morre ao fechar a janela
        threading.Thread(target=fetch, daemon=True).start()


# ── Ponto de entrada ──────────────────────────────────────────────────────────

root = tk.Tk()
app = App(root)
root.mainloop()  # mantém a janela aberta e à escuta de eventos até ser fechada
