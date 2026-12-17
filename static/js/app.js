const $ = (s) => document.querySelector(s);
let abaAtual = "classico";

const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

// ---------- abas ----------
document.querySelectorAll(".aba").forEach((b) =>
  b.addEventListener("click", () => {
    document.querySelectorAll(".aba").forEach((x) => x.classList.remove("ativa"));
    document.querySelectorAll(".painel").forEach((x) => x.classList.remove("ativo"));
    b.classList.add("ativa");
    abaAtual = b.dataset.aba;
    $("#" + abaAtual).classList.add("ativo");
    if ($("#pergunta").value.trim()) consultar();
  })
);

// ---------- exemplos ----------
document.querySelectorAll(".exemplos button").forEach((b) =>
  b.addEventListener("click", () => { $("#pergunta").value = b.dataset.q; consultar(); })
);

$("#form").addEventListener("submit", (e) => { e.preventDefault(); consultar(); });

// ---------- status ----------
fetch("/api/status").then((r) => r.json()).then((s) => {
  const el = $("#status");
  el.innerHTML = `📚 Corpus: <b>${s.passagens.toLocaleString("pt-BR")}</b> passagens de <b>${s.suratas}</b> suratas · Fonte: ${esc(s.fonte)}
    · Geração: <b>${s.llm ? "LLM (Claude)" : "extrativa"}</b>`;
  if (s.tipo === "amostra") el.classList.add("amostra");
}).catch(() => ($("#status").textContent = "Não foi possível carregar o status."));

// ---------- consulta ----------
async function consultar() {
  const pergunta = $("#pergunta").value.trim();
  if (!pergunta) return;
  const alvo = $("#res-" + abaAtual);
  alvo.innerHTML = '<p class="carregando">⏳ Consultando…</p>';
  try {
    const r = await fetch("/api/" + abaAtual, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pergunta, k: +$("#k").value }),
    });
    const d = await r.json();
    if (d.erro) throw new Error(d.erro);
    alvo.innerHTML = render(d, abaAtual);
  } catch (e) {
    alvo.innerHTML = `<p class="erro">Erro: ${esc(e.message)}</p>`;
  }
}

function cards(m) {
  const rot = {
    algoritmo: "Algoritmo", dimensao_vetor: "Dimensão do vetor", documentos: "Documentos",
    qubits_por_estado: "Qubits por estado", shots: "Shots", variancia_preservada_svd: "Variância SVD",
    tempo_recuperacao_ms: "Recuperação (ms)", tempo_geracao_ms: "Geração (ms)",
  };
  return `<div class="cards">${Object.entries(m).map(([k, v]) =>
    `<div class="card"><div class="r">${rot[k] || k}</div><div class="v">${esc(typeof v === "number" ? v.toLocaleString("pt-BR") : v)}</div></div>`
  ).join("")}</div>`;
}

function trechos(lista, quant) {
  if (!lista.length) return "<p class='vazio'>Nenhuma passagem encontrada.</p>";
  const max = Math.max(...lista.map((t) => t.score), 1e-9);
  return lista.map((t) => `
    <div class="trecho">
      <div class="ref">${esc(t.id)} — ${esc(t.nome)} <span class="score">(${esc(t.nome_pt)})</span></div>
      <div>${esc(t.texto)}</div>
      ${t.arabe ? `<div class="arabe">${esc(t.arabe)}</div>` : ""}
      <div class="barra"><span style="width:${(100 * t.score / max).toFixed(1)}%"></span></div>
      <div class="score">${quant
        ? `Fidelidade estimada |⟨q|d⟩|² = ${t.score} · exata = ${t.fidelidade_exata} · P(0) medido = ${t.p0}`
        : `Similaridade do cosseno = ${t.score}`}</div>
    </div>`).join("");
}

function blocoGrover(g) {
  if (!g) return "";
  const cols = g.rotulos.map((r, i) => `
    <div class="col"><div class="par">
      <div class="a" style="height:${g.prob_antes[i] * 100}%" title="antes ${g.prob_antes[i]}"></div>
      <div class="d" style="height:${g.prob_depois[i] * 100}%" title="depois ${g.prob_depois[i]}"></div>
    </div><div class="lab">|${i.toString(2).padStart(3, "0")}⟩<br>${esc(r)}</div></div>`).join("");
  return `<div class="bloco"><h3>🔁 Algoritmo de Grover (${g.qubits} qubits, ${g.iteracoes} iterações)</h3>
    <div class="grover">${cols}</div>
    <div class="legenda"><i style="background:#c7bde3"></i>superposição uniforme (${(g.prob_antes[0] * 100).toFixed(1)}%)
      <i style="background:var(--roxo)"></i>após Grover: estado marcado com ${(g.prob_depois[0] * 100).toFixed(1)}% de probabilidade</div></div>`;
}

function render(d, aba) {
  const quant = aba === "quantico";
  let html = cards(d.metricas);
  html += `<div class="bloco"><h3>💬 Resposta <span class="tag">${esc(d.modo_geracao)}</span></h3>
    <div class="resposta">${esc(d.resposta)}</div></div>`;
  if (quant && d.circuito) {
    const c = d.circuito;
    html += `<div class="bloco"><h3>⚛️ Circuito Swap Test</h3><pre class="circ">${esc(c.diagrama)}</pre>
      ${c.qubits_totais ? `<div class="score">Simulação exata por vetor de estado do 1º colocado: ${c.qubits_totais} qubits
      (${c.amplitudes_simuladas} amplitudes) · P(0) = ${c.p0_vetor_de_estado} · fidelidade = ${c.fidelidade_vetor_de_estado}</div>` : ""}</div>`;
    html += blocoGrover(d.grover);
  }
  html += `<div class="bloco"><h3>📜 Passagens recuperadas (contexto do RAG)</h3>${trechos(d.trechos, quant)}</div>`;
  return html;
}
