"""
Projeto Prático: RAG para consultar o Alcorão (Livro Sagrado)
Dashboard Flask com duas abas: Computação Clássica e Computação Quântica.
Autor: Pedro Paulo Ribeiro — www.inforpop.com
"""
import os
import threading

from flask import Flask, jsonify, render_template, request

from rag import RAGClassico, RAGQuantico, carregar_corpus

app = Flask(__name__)

_estado = {"pronto": False, "corpus": None, "classico": None, "quantico": None}
_trava = threading.Lock()


def motores():
    """Carrega o corpus e monta os índices uma única vez (lazy)."""
    if not _estado["pronto"]:
        with _trava:
            if not _estado["pronto"]:
                corpus = carregar_corpus()
                rc = RAGClassico(corpus["passagens"])
                rq = RAGQuantico(rc,
                                 n_qubits=int(os.environ.get("QUBITS", 4)),
                                 shots=int(os.environ.get("SHOTS", 2048)))
                _estado.update(corpus=corpus, classico=rc, quantico=rq, pronto=True)
    return _estado


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def status():
    e = motores()
    c = e["corpus"]
    suratas = len({p["surata"] for p in c["passagens"]})
    return jsonify({"fonte": c["fonte"], "tipo": c["tipo"],
                    "passagens": len(c["passagens"]), "suratas": suratas,
                    "llm": bool(os.environ.get("ANTHROPIC_API_KEY"))})


def _pergunta():
    dados = request.get_json(silent=True) or {}
    pergunta = (dados.get("pergunta") or "").strip()[:500]
    k = max(1, min(int(dados.get("k", 5)), 10))
    return pergunta, k


@app.route("/api/classico", methods=["POST"])
def api_classico():
    pergunta, k = _pergunta()
    if not pergunta:
        return jsonify({"erro": "Digite uma pergunta."}), 400
    return jsonify(motores()["classico"].responder(pergunta, k))


@app.route("/api/quantico", methods=["POST"])
def api_quantico():
    pergunta, k = _pergunta()
    if not pergunta:
        return jsonify({"erro": "Digite uma pergunta."}), 400
    return jsonify(motores()["quantico"].responder(pergunta, k))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
