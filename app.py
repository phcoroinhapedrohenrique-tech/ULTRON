
import os
import sqlite3
import json
import urllib.request
import urllib.error

from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "ultron.db")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


# =========================
# BANCO DE DADOS
# =========================

def conectar_banco():
    return sqlite3.connect(DB_PATH)


def iniciar_banco():
    with conectar_banco() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS tarefas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                descricao TEXT NOT NULL,
                concluida INTEGER DEFAULT 0
            )
        """)


iniciar_banco()


# =========================
# INTERFACE DO ULTRON
# =========================

HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ULTRON</title>

<style>
* {
    box-sizing: border-box;
}

body {
    margin: 0;
    background: #05090f;
    color: #e8faff;
    font-family: Arial, sans-serif;
}

header {
    text-align: center;
    padding: 22px;
    border-bottom: 1px solid #087e9c;
    color: #00d9ff;
    letter-spacing: 5px;
    font-size: 25px;
    font-weight: bold;
    text-shadow: 0 0 15px #00cfff;
}

.status {
    text-align: center;
    color: #00d9ff;
    font-size: 12px;
    margin: 15px;
}

.container {
    max-width: 850px;
    margin: auto;
    padding: 15px;
}

.face {
    width: 125px;
    height: 125px;
    margin: 20px auto;
    border: 2px solid #00cfff;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 0 25px #007b9c;
    font-size: 45px;
}

h2 {
    color: #00d9ff;
    font-size: 17px;
}

.panel {
    background: #0a1520;
    border: 1px solid #07516a;
    border-radius: 12px;
    padding: 16px;
    margin: 15px 0;
}

#messages {
    height: 280px;
    overflow-y: auto;
    background: #03080d;
    border: 1px solid #123747;
    border-radius: 8px;
    padding: 12px;
}

.message {
    margin: 10px 0;
    line-height: 1.5;
    overflow-wrap: anywhere;
}

.user {
    color: #ffffff;
}

.bot {
    color: #00d9ff;
}

input {
    width: 100%;
    padding: 13px;
    background: #03080d;
    color: white;
    border: 1px solid #087e9c;
    border-radius: 7px;
    margin: 8px 0;
    font-size: 15px;
}

button {
    background: #07384a;
    color: #00d9ff;
    border: 1px solid #00a9ce;
    padding: 12px 16px;
    border-radius: 7px;
    cursor: pointer;
    margin: 4px 2px;
}

button:hover {
    background: #07536b;
}

.task {
    padding: 10px;
    border-bottom: 1px solid #164253;
    display: flex;
    justify-content: space-between;
    gap: 10px;
}

.done {
    text-decoration: line-through;
    opacity: 0.5;
}

.footer {
    text-align: center;
    color: #426575;
    font-size: 11px;
    padding: 25px;
}
</style>
</head>

<body>

<header>ULTRON</header>

<div class="status" id="status">
SISTEMA INICIALIZADO
</div>

<div class="container">

    <div class="face">◉</div>

    <div class="panel">
        <h2>INTERFACE DE COMANDO</h2>

        <div id="messages">
            <div class="message bot">
                ULTRON: Sistema iniciado. Aguardando comando.
            </div>
        </div>

        <input id="messageInput"
               placeholder="Digite seu comando..."
               onkeydown="if(event.key==='Enter') enviarMensagem()">

        <button onclick="enviarMensagem()">ENVIAR</button>
        <button onclick="ouvir()">🎤 FALAR</button>
        <button onclick="pararVoz()">PARAR VOZ</button>
    </div>

    <div class="panel">
        <h2>GERENCIADOR DE TAREFAS</h2>

        <input id="taskInput"
               placeholder="Digite uma tarefa...">

        <button onclick="adicionarTarefa()">ADICIONAR</button>

        <div id="tasks"></div>
    </div>

</div>

<div class="footer">
ULTRON SYSTEM — PRIMEIRA VERSÃO
</div>

<script>

const messages = document.getElementById("messages");
const statusText = document.getElementById("status");

function adicionarMensagem(texto, classe) {
    const div = document.createElement("div");
    div.className = "message " + classe;
    div.textContent = texto;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
}

async function enviarMensagem() {
    const input = document.getElementById("messageInput");
    const mensagem = input.value.trim();

    if (!mensagem) return;

    input.value = "";
    adicionarMensagem("VOCÊ: " + mensagem, "user");

    statusText.textContent = "PROCESSANDO COMANDO...";

    try {
        const resposta = await fetch("/chat", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({message: mensagem})
        });

        const dados = await resposta.json();

        if (!resposta.ok) {
            throw new Error(dados.error || "Erro no servidor.");
        }

        adicionarMensagem("ULTRON: " + dados.reply, "bot");
        falar(dados.reply);

    } catch (erro) {
        adicionarMensagem("ERRO: " + erro.message, "bot");
    }

    statusText.textContent = "SISTEMA ONLINE";
}

function falar(texto) {
    if (!("speechSynthesis" in window)) return;

    window.speechSynthesis.cancel();

    const fala = new SpeechSynthesisUtterance(texto);
    fala.lang = "pt-BR";
    fala.rate = 1;
    window.speechSynthesis.speak(fala);
}

function pararVoz() {
    window.speechSynthesis.cancel();
}

function ouvir() {
    const Reconhecimento =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!Reconhecimento) {
        alert("Reconhecimento de voz não disponível neste navegador.");
        return;
    }

    const reconhecimento = new Reconhecimento();
    reconhecimento.lang = "pt-BR";
    reconhecimento.interimResults = false;

    statusText.textContent = "ESCUTANDO...";

    reconhecimento.onresult = function(event) {
        document.getElementById("messageInput").value =
            event.results[0][0].transcript;

        enviarMensagem();
    };

    reconhecimento.onerror = function() {
        statusText.textContent = "ERRO NO RECONHECIMENTO DE VOZ";
    };

    reconhecimento.onend = function() {
        statusText.textContent = "SISTEMA ONLINE";
    };

    reconhecimento.start();
}


// =========================
// TAREFAS
// =========================

async function carregarTarefas() {
    const resposta = await fetch("/tasks");
    const tarefas = await resposta.json();

    const area = document.getElementById("tasks");
    area.replaceChildren();

    tarefas.forEach(tarefa => {
        const linha = document.createElement("div");
        linha.className = "task";

        const descricao = document.createElement("span");
        descricao.textContent = tarefa.descricao;
        if (tarefa.concluida) descricao.className = "done";

        const botoes = document.createElement("span");

        const concluir = document.createElement("button");
        concluir.textContent = tarefa.concluida ? "DESFAZER" : "OK";
        concluir.onclick = () => alterarTarefa(tarefa.id, !tarefa.concluida);

        const excluir = document.createElement("button");
        excluir.textContent = "EXCLUIR";
        excluir.onclick = () => excluirTarefa(tarefa.id);

        botoes.append(concluir, excluir);
        linha.append(descricao, botoes);
        area.appendChild(linha);
    });
}

async function adicionarTarefa() {
    const input = document.getElementById("taskInput");
    const descricao = input.value.trim();

    if (!descricao) return;

    await fetch("/tasks", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({descricao})
    });

    input.value = "";
    carregarTarefas();
}

async function alterarTarefa(id, concluida) {
    await fetch("/tasks/" + id, {
        method: "PATCH",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({concluida})
    });

    carregarTarefas();
}

async function excluirTarefa(id) {
    await fetch("/tasks/" + id, {method: "DELETE"});
    carregarTarefas();
}

carregarTarefas();

</script>
</body>
</html>
"""


# =========================
# ROTAS DO SISTEMA
# =========================

@app.route("/")
def inicio():
    return render_template_string(HTML)


@app.route("/chat", methods=["POST"])
def chat():
    dados = request.get_json(silent=True) or {}
    mensagem = str(dados.get("message", "")).strip()

    if not mensagem:
        return jsonify({"error": "Mensagem vazia."}), 400

    if not OPENAI_API_KEY:
        return jsonify({
            "reply": "Estou funcionando, mas preciso configurar a chave da API para ativar a inteligência artificial."
        })

    payload = {
        "model": OPENAI_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Você é ULTRON, um assistente pessoal de inteligência artificial. "
                    "Responda em português brasileiro, com clareza e objetividade. "
                    "Não afirme que executou ações que não realizou."
                )
            },
            {"role": "user", "content": mensagem}
        ]
    }

    requisicao = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + OPENAI_API_KEY,
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(requisicao, timeout=60) as resposta:
            resultado = json.loads(resposta.read().decode("utf-8"))

        texto = resultado["choices"][0]["message"]["content"]
        return jsonify({"reply": texto})

    except urllib.error.HTTPError as erro:
        detalhe = erro.read().decode("utf-8", errors="replace")
        print("Erro da API:", detalhe)
        return jsonify({"error": "A API recusou a solicitação. Verifique a chave e os créditos."}), 502

    except Exception as erro:
        print("Erro:", erro)
        return jsonify({"error": "Não foi possível conectar à inteligência artificial."}), 502


@app.route("/tasks", methods=["GET"])
def listar_tarefas():
    with conectar_banco() as con:
        linhas = con.execute(
            "SELECT id, descricao, concluida FROM tarefas ORDER BY id DESC"
        ).fetchall()

    return jsonify([
        {
            "id": linha[0],
            "descricao": linha[1],
            "concluida": bool(linha[2])
        }
        for linha in linhas
    ])


@app.route("/tasks", methods=["POST"])
def criar_tarefa():
    dados = request.get_json(silent=True) or {}
    descricao = str(dados.get("descricao", "")).strip()

    if not descricao:
        return jsonify({"error": "Informe uma tarefa."}), 400

    with conectar_banco() as con:
        cursor = con.execute(
            "INSERT INTO tarefas (descricao) VALUES (?)",
            (descricao,)
        )
        tarefa_id = cursor.lastrowid

    return jsonify({"id": tarefa_id, "descricao": descricao}), 201


@app.route("/tasks/<int:tarefa_id>", methods=["PATCH"])
def atualizar_tarefa(tarefa_id):
    dados = request.get_json(silent=True) or {}
    concluida = bool(dados.get("concluida", False))

    with conectar_banco() as con:
        cursor = con.execute(
            "UPDATE tarefas SET concluida = ? WHERE id = ?",
            (int(concluida), tarefa_id)
        )

    if cursor.rowcount == 0:
        return jsonify({"error": "Tarefa não encontrada."}), 404

    return jsonify({"success": True})


@app.route("/tasks/<int:tarefa_id>", methods=["DELETE"])
def remover_tarefa(tarefa_id):
    with conectar_banco() as con:
        cursor = con.execute(
            "DELETE FROM tarefas WHERE id = ?",
            (tarefa_id,)
        )

    if cursor.rowcount == 0:
        return jsonify({"error": "Tarefa não encontrada."}), 404

    return jsonify({"success": True})


# =========================
# INICIAR SERVIDOR
# =========================

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
