"""
RAG — Computação Quântica (simulada em NumPy, sem dependências pesadas)

Pipeline:
  1. Os vetores TF-IDF são comprimidos com SVD para 2^n dimensões (n qubits).
  2. Codificação por amplitude: cada passagem vira um estado |d> de n qubits,
     e a pergunta vira |q>.
  3. Swap Test: circuito com 1 ancila + 2 registradores de n qubits
        |0>──H──●──H──M        P(0) = (1 + |<q|d>|²) / 2
        |q>─────×─────
        |d>─────×─────
     A fidelidade |<q|d>|² é ESTIMADA a partir de "shots" (medições amostradas),
     exatamente como aconteceria num computador quântico real.
  4. Algoritmo de Grover sobre os 8 melhores candidatos (3 qubits) amplifica
     a probabilidade de medir a passagem mais relevante.
"""
import math
import time

import numpy as np
from sklearn.decomposition import TruncatedSVD

from .texto import preprocessar

# ------------------------------------------------------------------ portas
H = np.array([[1, 1], [1, -1]]) / math.sqrt(2)


def _aplicar_1q(estado, porta, alvo, n):
    """Aplica uma porta de 1 qubit ao qubit `alvo` (0 = mais significativo)."""
    psi = estado.reshape([2] * n)
    psi = np.moveaxis(np.tensordot(porta, psi, axes=([1], [alvo])), 0, alvo)
    return psi.reshape(-1)


def _cswap_registradores(estado, n_reg):
    """Controlled-SWAP: ancila (qubit 0) controla a troca dos registradores A e B."""
    dim = 2 ** n_reg
    psi = estado.reshape(2, dim, dim).copy()
    psi[1] = psi[1].T          # ancila = 1 -> troca |a>|b> por |b>|a>
    return psi.reshape(-1)


def swap_test_statevector(q, d):
    """Simulação exata (vetor de estado) do circuito Swap Test."""
    n_reg = int(math.log2(len(q)))
    n = 1 + 2 * n_reg
    estado = np.kron(np.array([1.0, 0.0]), np.kron(q, d))
    estado = _aplicar_1q(estado, H, 0, n)
    estado = _cswap_registradores(estado, n_reg)
    estado = _aplicar_1q(estado, H, 0, n)
    p0 = float(np.sum(np.abs(estado.reshape(2, -1)[0]) ** 2))
    return p0, n


def grover(n_qubits, marcado, iteracoes=None):
    """Grover em vetor de estado; devolve probabilidades antes/depois."""
    N = 2 ** n_qubits
    if iteracoes is None:
        iteracoes = max(1, int(math.floor(math.pi / 4 * math.sqrt(N))))
    psi = np.ones(N) / math.sqrt(N)                     # H^n |0>
    antes = (np.abs(psi) ** 2).tolist()
    for _ in range(iteracoes):
        psi[marcado] *= -1                              # oráculo
        psi = 2 * psi.mean() - psi                      # difusor (inversão sobre a média)
    depois = (np.abs(psi) ** 2).tolist()
    return antes, depois, iteracoes


def diagrama_swap_test(n_reg):
    linhas = ["anc : |0⟩ ─H───●───H─ M"]
    for i in range(n_reg):
        linhas.append(f"q{i}  : |q⟩ ─────×─────")
    for i in range(n_reg):
        linhas.append(f"d{i}  : |d⟩ ─────×─────")
    linhas.append(f"P(0) = (1 + |⟨q|d⟩|²)/2   →   |⟨q|d⟩|² = 2·P(0) − 1")
    return "\n".join(linhas)


# ------------------------------------------------------------------ RAG
class RAGQuantico:
    def __init__(self, rag_classico, n_qubits=4, shots=2048, seed=42):
        self.rc = rag_classico
        self.passagens = rag_classico.passagens
        self.n_qubits = n_qubits
        self.dim = 2 ** n_qubits
        self.shots = shots
        self.rng = np.random.default_rng(seed)

        X = rag_classico.matriz
        k = max(1, min(self.dim, X.shape[0] - 1, X.shape[1] - 1))
        self.svd = TruncatedSVD(n_components=k, random_state=seed)
        Z = self.svd.fit_transform(X)
        self.variancia = float(self.svd.explained_variance_ratio_.sum())
        self.estados = self._amplitudes(Z)

    def _amplitudes(self, Z):
        if Z.shape[1] < self.dim:                       # completa até 2^n amplitudes
            Z = np.hstack([Z, np.zeros((Z.shape[0], self.dim - Z.shape[1]))])
        normas = np.linalg.norm(Z, axis=1, keepdims=True)
        normas[normas == 0] = 1
        return Z / normas

    def recuperar(self, pergunta, k=5):
        qv = self.rc.vetorizador.transform([preprocessar(pergunta)])
        if qv.nnz == 0:
            return [], None, None
        q = self._amplitudes(self.svd.transform(qv))[0]

        # Fidelidade teórica |<q|d>|² e estimativa por shots (como no hardware)
        fid = (self.estados @ q) ** 2
        p0 = (1 + fid) / 2
        contagens0 = self.rng.binomial(self.shots, p0)
        fid_est = np.clip(2 * contagens0 / self.shots - 1, 0, 1)

        idx = np.argsort(-fid_est)[:k]
        trechos = [dict(self.passagens[i],
                        score=round(float(fid_est[i]), 4),
                        fidelidade_exata=round(float(fid[i]), 4),
                        p0=round(float(contagens0[i] / self.shots), 4))
                   for i in idx if fid_est[i] > 0]
        return trechos, q, idx

    def responder(self, pergunta, k=5):
        t0 = time.perf_counter()
        trechos, q, idx = self.recuperar(pergunta, k)
        t1 = time.perf_counter()

        circuito = {"qubits_por_registrador": self.n_qubits,
                    "diagrama": diagrama_swap_test(self.n_qubits)}
        grover_info = None
        if trechos:
            p0_exato, n_total = swap_test_statevector(q, self.estados[idx[0]])
            circuito.update({
                "qubits_totais": n_total,
                "amplitudes_simuladas": 2 ** n_total,
                "p0_vetor_de_estado": round(p0_exato, 4),
                "fidelidade_vetor_de_estado": round(2 * p0_exato - 1, 4),
            })
            # Grover sobre os 8 melhores (3 qubits), marcando o 1º colocado
            antes, depois, it = grover(3, marcado=0)
            rotulos = [self.passagens[i]["id"] for i in
                       np.argsort(-((self.estados @ q) ** 2))[:8]]
            grover_info = {"qubits": 3, "iteracoes": it, "rotulos": rotulos,
                           "prob_antes": [round(x, 4) for x in antes],
                           "prob_depois": [round(x, 4) for x in depois]}

        resposta, modo = self.rc.gerar(pergunta, trechos)
        t2 = time.perf_counter()
        return {
            "resposta": resposta,
            "modo_geracao": modo,
            "trechos": trechos,
            "circuito": circuito,
            "grover": grover_info,
            "metricas": {
                "algoritmo": "SVD → codificação por amplitude → Swap Test (+ Grover)",
                "qubits_por_estado": self.n_qubits,
                "shots": self.shots,
                "variancia_preservada_svd": round(self.variancia, 4),
                "documentos": len(self.passagens),
                "tempo_recuperacao_ms": round((t1 - t0) * 1000, 2),
                "tempo_geracao_ms": round((t2 - t1) * 1000, 2),
            },
        }
