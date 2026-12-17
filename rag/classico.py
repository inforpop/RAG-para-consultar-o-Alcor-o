"""
RAG — Computação Clássica
  Recuperação: TF-IDF (unigramas + bigramas) + similaridade do cosseno
  Geração:     Claude (Anthropic) se ANTHROPIC_API_KEY estiver definida;
               caso contrário, resposta extrativa montada com as passagens.
"""
import os
import time

import numpy as np
import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .texto import preprocessar

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
MODELO = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")


class RAGClassico:
    def __init__(self, passagens):
        self.passagens = passagens
        docs = [preprocessar(f'{p["nome"]} {p["nome_pt"]} {p["texto"]}') for p in passagens]
        self.vetorizador = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)
        self.matriz = self.vetorizador.fit_transform(docs)

    # ---------------- Recuperação ----------------
    def recuperar(self, pergunta, k=5):
        q = self.vetorizador.transform([preprocessar(pergunta)])
        scores = cosine_similarity(q, self.matriz).ravel()
        idx = np.argsort(-scores)[:k]
        return [dict(self.passagens[i], score=round(float(scores[i]), 4))
                for i in idx if scores[i] > 0]

    # ---------------- Geração ----------------
    @staticmethod
    def contexto(trechos):
        return "\n".join(f'[{t["id"]} — {t["nome"]} ({t["nome_pt"]})] {t["texto"]}' for t in trechos)

    def gerar(self, pergunta, trechos):
        if not trechos:
            return ("Não encontrei passagens relacionadas a essa pergunta. "
                    "Tente outras palavras (ex.: jejum, pais, paciência, Maria, José, caridade)."), "sem resultados"

        chave = os.environ.get("ANTHROPIC_API_KEY")
        if chave:
            try:
                prompt = (
                    "Você é um assistente que responde perguntas sobre o Alcorão com respeito e neutralidade. "
                    "Responda em português, usando APENAS as passagens abaixo, e cite as referências "
                    "(surata:versículo). Se as passagens não bastarem, diga isso.\n\n"
                    f"PASSAGENS:\n{self.contexto(trechos)}\n\nPERGUNTA: {pergunta}"
                )
                r = requests.post(
                    ANTHROPIC_URL,
                    headers={"x-api-key": chave, "anthropic-version": "2023-06-01",
                             "content-type": "application/json"},
                    json={"model": MODELO, "max_tokens": 700,
                          "messages": [{"role": "user", "content": prompt}]},
                    timeout=60,
                )
                r.raise_for_status()
                return r.json()["content"][0]["text"], f"LLM ({MODELO})"
            except Exception as e:
                print(f"[classico] LLM indisponível: {e}")

        # Geração extrativa (sem LLM)
        melhor = trechos[0]
        linhas = [f'A passagem mais relacionada é {melhor["id"]} ({melhor["nome"]} — {melhor["nome_pt"]}):',
                  f'“{melhor["texto"]}”']
        if len(trechos) > 1:
            refs = ", ".join(f'{t["id"]} ({t["nome"]})' for t in trechos[1:])
            linhas.append(f"Veja também: {refs}.")
        return "\n\n".join(linhas), "extrativa (sem LLM)"

    def responder(self, pergunta, k=5):
        t0 = time.perf_counter()
        trechos = self.recuperar(pergunta, k)
        t1 = time.perf_counter()
        resposta, modo = self.gerar(pergunta, trechos)
        t2 = time.perf_counter()
        return {
            "resposta": resposta,
            "modo_geracao": modo,
            "trechos": trechos,
            "metricas": {
                "algoritmo": "TF-IDF (1-2 gramas) + cosseno",
                "dimensao_vetor": int(self.matriz.shape[1]),
                "documentos": int(self.matriz.shape[0]),
                "tempo_recuperacao_ms": round((t1 - t0) * 1000, 2),
                "tempo_geracao_ms": round((t2 - t1) * 1000, 2),
            },
        }
