"""
Carregamento do corpus do Alcorão (Livro Sagrado do Islã).

Ordem de prioridade:
  1. data/alcorao_pt.json  -> texto completo baixado com scripts/baixar_alcorao.py
  2. Download automático da API pública api.alquran.cloud (cache em /tmp)
  3. data/amostra_alcorao.json -> amostra didática (resumos), para o app nunca ficar vazio

Formato interno de cada passagem:
  {"id": "2:255", "surata": 2, "nome": "Al-Baqarah", "nome_pt": "A Vaca",
   "versiculo": 255, "texto": "...", "arabe": "..."}
"""
import json
import os

import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ_COMPLETO = os.path.join(BASE_DIR, "data", "alcorao_pt.json")
ARQ_AMOSTRA = os.path.join(BASE_DIR, "data", "amostra_alcorao.json")
ARQ_CACHE = os.path.join("/tmp", "alcorao_pt_cache.json")

API = "https://api.alquran.cloud/v1/quran/{edicao}"
EDICAO_PT = os.environ.get("ALCORAO_EDICAO", "pt.elhayek")   # tradução em português
EDICAO_AR = "quran-simple"                                  # texto original em árabe


def baixar_da_api(timeout=40):
    """Baixa o Alcorão completo (114 suratas, 6236 versículos) em português + árabe."""
    pt = requests.get(API.format(edicao=EDICAO_PT), timeout=timeout).json()["data"]["surahs"]
    try:
        ar = requests.get(API.format(edicao=EDICAO_AR), timeout=timeout).json()["data"]["surahs"]
    except Exception:
        ar = None

    passagens = []
    for i, s in enumerate(pt):
        arabes = {a["numberInSurah"]: a["text"] for a in ar[i]["ayahs"]} if ar else {}
        for a in s["ayahs"]:
            n = a["numberInSurah"]
            passagens.append({
                "id": f'{s["number"]}:{n}',
                "surata": s["number"],
                "nome": s.get("englishName", ""),
                "nome_pt": s.get("englishNameTranslation", ""),
                "versiculo": n,
                "texto": a["text"],
                "arabe": arabes.get(n, ""),
            })
    return {"fonte": f"api.alquran.cloud ({EDICAO_PT})", "tipo": "completo", "passagens": passagens}


def _ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def carregar_corpus():
    # 1) arquivo completo no projeto
    if os.path.exists(ARQ_COMPLETO):
        return _ler(ARQ_COMPLETO)
    # 2) cache de download anterior
    if os.path.exists(ARQ_CACHE):
        return _ler(ARQ_CACHE)
    # 3) download automático (Heroku tem acesso à internet)
    if os.environ.get("ALCORAO_DOWNLOAD", "1") == "1":
        try:
            dados = baixar_da_api()
            with open(ARQ_CACHE, "w", encoding="utf-8") as f:
                json.dump(dados, f, ensure_ascii=False)
            return dados
        except Exception as e:  # sem internet: segue para a amostra
            print(f"[corpus] download indisponível: {e}")
    # 4) amostra didática
    return _ler(ARQ_AMOSTRA)
