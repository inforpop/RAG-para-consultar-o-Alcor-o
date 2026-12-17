# 📖 RAG para consultar o Alcorão — Computação Clássica × Quântica

📞 Meus Contatos: [www.inforpop.com](https://www.inforpop.com)
📱 WhatsApp: [55 21 99961-8643](https://wa.me/5521999618643)
✉️ Email: inforpop@hotmail.com
🔗 LinkedIn: [Pedro Paulo Ribeiro](https://www.linkedin.com/in/pedro-paulo-ribeiro-pcd-1451498/) (https://www.linkedin.com/in/pedro-paulo-ribeiro-pcd-1451498/)

![Qualidade, Agilidade, Simplicidade — Diploma de Ciência de Dados](static/img/diploma.png)

Projeto prático de **RAG (Retrieval-Augmented Generation)** em **Python/Flask** para consultar o
Alcorão, o Livro Sagrado do Islã, com um dashboard de duas abas:

| Aba | Recuperação | Geração |
|---|---|---|
| 🖥️ **Computação Clássica** | TF-IDF (1–2 gramas) + similaridade do cosseno | Claude (se `ANTHROPIC_API_KEY`) ou extrativa |
| ⚛️ **Computação Quântica** | SVD → codificação por amplitude (n qubits) → **Swap Test** com shots → **Grover** | a mesma |

## Estrutura

```
rag-alcorao/
├── app.py                  # Flask: rotas / , /api/status, /api/classico, /api/quantico
├── rag/
│   ├── corpus.py           # carrega o Alcorão (arquivo, download da API ou amostra)
│   ├── texto.py            # normalização e stopwords em português
│   ├── classico.py         # RAG clássico (TF-IDF + cosseno + LLM)
│   └── quantico.py         # RAG quântico (amplitudes, Swap Test, Grover) em NumPy
├── templates/index.html    # dashboard com as duas abas e o cabeçalho de contatos
├── static/css, static/js, static/img/diploma.png
├── data/amostra_alcorao.json   # 20 resumos temáticos (funciona offline)
├── scripts/baixar_alcorao.py   # baixa os 6.236 versículos (português + árabe)
├── requirements.txt · Procfile · .python-version
```

## O corpus

1. `data/alcorao_pt.json` — texto completo (gerado por `scripts/baixar_alcorao.py`);
2. se não existir, o app **baixa automaticamente** de `api.alquran.cloud` (tradução `pt.elhayek` + árabe) e guarda em cache;
3. sem internet, usa `data/amostra_alcorao.json` (resumos didáticos escritos para o projeto — **não** são a tradução literal).

A edição em português pode ser trocada pela variável `ALCORAO_EDICAO`.

## Rodar localmente

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
python scripts/baixar_alcorao.py   # opcional: texto completo
python app.py                       # http://localhost:5000
```

## Implantação no Heroku

```bash
heroku login
git init && git add . && git commit -m "RAG do Alcorão - clássico x quântico"
heroku create rag-alcorao-inforpop
heroku config:set ANTHROPIC_API_KEY=sua_chave      # opcional: respostas geradas por LLM
heroku config:set QUBITS=4 SHOTS=2048               # opcional
git push heroku main
heroku open
```

Variáveis de ambiente:

| Variável | Padrão | Uso |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | ativa a geração com Claude |
| `ANTHROPIC_MODEL` | `claude-sonnet-5-5` | modelo usado |
| `ALCORAO_EDICAO` | `pt.elhayek` | tradução baixada da API |
| `ALCORAO_DOWNLOAD` | `1` | `0` desliga o download automático |
| `QUBITS` | `4` | qubits por estado (2^n dimensões) |
| `SHOTS` | `2048` | medições do Swap Test |

## A parte quântica, em resumo

- **Codificação por amplitude:** um vetor de 2ⁿ números normalizado vira o estado de n qubits.
- **Swap Test:** `P(0) = (1 + |⟨q|d⟩|²)/2`. Medindo a ancila muitas vezes (shots), estima-se a
  semelhança entre pergunta e versículo — como num computador quântico real.
- **Grover:** com 3 qubits (8 candidatos) e 2 iterações, a probabilidade do estado marcado sobe de
  12,5% para cerca de 94,5%.
- Toda a simulação roda em NumPy (vetor de estado), leve o bastante para o Heroku.

---
Projeto educacional de Ciência de Dados. Consulta respeitosa ao texto sagrado; para estudo religioso,
consulte também estudiosos e traduções reconhecidas.
