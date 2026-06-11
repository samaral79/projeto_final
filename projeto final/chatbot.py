import os
import threading
from openai import OpenAI
import tkinter as tk
from tkinter import scrolledtext

# ── Lógica da API ─────────────────────────────────────────────────────────────

def request(user_message):
    """Envia a mensagem à API do DeepSeek e devolve a resposta em texto."""

    # Lê a chave da API a partir das variáveis de ambiente (mais seguro do que
    # escrever a chave diretamente no código)
    api_key = os.environ.get('DEEPSEEK_API_KEY')
    if not api_key:
        raise RuntimeError("DEEPSEEK_API_KEY não definido no ambiente.")

    # Cria o cliente OpenAI apontado para o endpoint do DeepSeek
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com"
    )

    # Faz o pedido ao modelo — stream=False significa que espera pela resposta
    # completa antes de a devolver (ao contrário de receber pedaço a pedaço)
    response = client.chat.completions.create(
        model="deepseek-v4-pro",
        messages=[
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": user_message},  # mensagem do utilizador
        ],
        stream=False,
        reasoning_effort="high",                        # nível de raciocínio máximo
        extra_body={"thinking": {"type": "enabled"}}    # ativa o modo de pensamento
    )

    # Devolve apenas o texto da resposta
    return response.choices[0].message.content


# ── Lógica do botão Enviar ────────────────────────────────────────────────────

def send_message():
    """Lê o input do utilizador, mostra-o no chat e lança a chamada à API
    numa thread separada para não bloquear a interface gráfica."""

    user_input = entry.get().strip()  # lê e limpa espaços em branco
    if not user_input:
        return  # não faz nada se o campo estiver vazio

    # Mostra a mensagem do utilizador na área de chat
    # É necessário ativar o widget antes de escrever e desativá-lo depois,
    # para impedir que o utilizador edite o histórico diretamente
    chat_display.config(state=tk.NORMAL)
    chat_display.insert(tk.END, f"Tu:       {user_input}\n\n")
    chat_display.config(state=tk.DISABLED)
    chat_display.see(tk.END)  # faz scroll automático para o fim

    entry.delete(0, tk.END)                             # limpa o campo de input
    send_btn.config(state=tk.DISABLED, text="A aguardar...")  # desativa botão enquanto aguarda

    def fetch():
        """Função que corre na thread secundária — chama a API e atualiza a UI
        quando a resposta chega."""
        try:
            reply = request(user_input)  # chama a API (pode demorar vários segundos)

            # Atualiza a área de chat com a resposta do modelo
            chat_display.config(state=tk.NORMAL)
            chat_display.insert(tk.END, f"DeepSeek: {reply}\n\n")
            chat_display.config(state=tk.DISABLED)
            chat_display.see(tk.END)

        except Exception as e:
            # Se algo correr mal (sem internet, chave inválida, etc.) mostra o erro
            chat_display.config(state=tk.NORMAL)
            chat_display.insert(tk.END, f"Erro: {e}\n\n")
            chat_display.config(state=tk.DISABLED)

        finally:
            # Reativa sempre o botão, mesmo que tenha ocorrido um erro
            send_btn.config(state=tk.NORMAL, text="Enviar")

    # Lança fetch() numa thread separada para que a UI fique sempre responsiva.
    # daemon=True garante que a thread morre quando a janela é fechada
    threading.Thread(target=fetch, daemon=True).start()


# ── Janela principal ──────────────────────────────────────────────────────────

root = tk.Tk()
root.title("DeepSeek Chat")
root.geometry("720x520")
root.configure(bg="#1e1e2e")  # fundo escuro
root.resizable(True, True)    # janela redimensionável

# ── Área de conversa ──────────────────────────────────────────────────────────

# ScrolledText é um widget de texto com barra de scroll incluída
chat_display = scrolledtext.ScrolledText(
    root,
    state=tk.DISABLED,      # só de leitura — o utilizador não pode editar
    wrap=tk.WORD,           # quebra de linha por palavra (não a meio de uma palavra)
    font=("Helvetica", 11),
    bg="#2e2e3e",           # fundo do chat ligeiramente mais claro que a janela
    fg="#cdd6f4",           # cor do texto (branco suave)
    insertbackground="white",
    relief=tk.FLAT,         # sem borda visível
    padx=12,
    pady=10,
)
chat_display.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

# ── Frame de input (campo de texto + botão) ───────────────────────────────────

# Frame agrupa o campo de escrita e o botão na mesma linha
input_frame = tk.Frame(root, bg="#1e1e2e")
input_frame.pack(fill=tk.X, padx=12, pady=(0, 12))

entry = tk.Entry(
    input_frame,
    font=("Helvetica", 11),
    bg="#313244",           # fundo do campo de input
    fg="#cdd6f4",           # cor do texto
    insertbackground="white",  # cor do cursor de escrita
    relief=tk.FLAT,
    bd=6,                   # padding interno via border
)
entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
entry.bind("<Return>", lambda e: send_message())  # pressionar Enter envia a mensagem
entry.focus()  # coloca o cursor no campo de input ao arrancar

send_btn = tk.Button(
    input_frame,
    text="Enviar",
    command=send_message,   # chama send_message ao clicar
    font=("Helvetica", 11, "bold"),
    bg="#89b4fa",           # azul claro (estilo Catppuccin)
    fg="#1e1e2e",           # texto escuro para contraste
    activebackground="#74c7ec",  # cor ao passar o rato por cima
    relief=tk.FLAT,
    padx=14,
    pady=6,
    cursor="hand2",         # cursor de mão ao passar no botão
)
send_btn.pack(side=tk.RIGHT)

# ── Inicia a interface ────────────────────────────────────────────────────────

# mainloop() mantém a janela aberta e à escuta de eventos (cliques, teclas, etc.)
# O programa só termina quando a janela é fechada
root.mainloop()