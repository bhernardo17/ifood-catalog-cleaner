// Motor do limpador em JavaScript: a mesma lógica de ifood_cleaner/motor.py.
// As duas versões leem regras.json e passam pelos mesmos casos de
// tests/casos.json, então decidem igual. Tudo roda no navegador.

import REGRAS from "../../ifood_cleaner/regras.json";

export { REGRAS };
export const TEXTOS = REGRAS.textos;
export const CAMPOS = ["nome", "preco", "estoque", "codigo_barras", "codigo_interno", "status"];
const ORDEM_DETECCAO = ["codigo_barras", "nome", "preco", "estoque", "codigo_interno", "status"];

export const ATIVO = "ativo";
export const INATIVO = "inativo";
export const FORA = "fora";

// --- Texto ------------------------------------------------------------------

export const vazio = (v) => v === null || v === undefined || (typeof v === "number" && Number.isNaN(v)) || String(v).trim() === "";

export function normalizar(v) {
  if (vazio(v)) return "";
  const semAcento = String(v).normalize("NFKD").replace(/[^\x00-\x7F]/g, "");
  return semAcento.toUpperCase().split(/\s+/).filter(Boolean).join(" ");
}

export const normalizarCabecalho = (v) => normalizar(v).replace(/[^A-Z0-9]+/g, " ").split(" ").filter(Boolean).join(" ");

const escapar = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

export function padrao(palavras) {
  const termos = [...new Set(palavras.map(normalizar).filter(Boolean))].sort((a, b) => b.length - a.length);
  if (!termos.length) return null;
  return new RegExp(`\\b(?:${termos.map(escapar).join("|")})S?\\b`);
}

const casa = (re, texto) => Boolean(re && re.test(texto));

// --- Números e códigos ------------------------------------------------------

export function paraNumero(v) {
  if (vazio(v)) return null;
  if (typeof v === "number") return v;
  let t = String(v).replace("R$", "").replace(/ /g, "").trim();
  if (t.includes(",")) t = t.replace(/\./g, "").replace(",", ".");
  if (!/^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/i.test(t)) return null;
  return Number(t);
}

export function limparCodigo(v) {
  if (vazio(v)) return "";
  if (typeof v === "number" && Number.isInteger(v)) return String(v);
  const t = String(v).trim();
  return /^\d+\.0$/.test(t) ? t.slice(0, -2) : t;
}

export function eanValido(codigo) {
  if (!/^(\d{8}|\d{12,14})$/.test(codigo) || /^0+$/.test(codigo)) return false;
  const corpo = codigo.slice(0, -1);
  const digito = Number(codigo.at(-1));
  let soma = 0;
  [...corpo].reverse().forEach((d, i) => { soma += Number(d) * (i % 2 === 0 ? 3 : 1); });
  return (10 - (soma % 10)) % 10 === digito;
}

// --- Colunas ----------------------------------------------------------------

function pontos(cabecalho, campo) {
  if (!cabecalho) return 0;
  const cab = ` ${cabecalho} `;
  if (REGRAS.evitar[campo].some((e) => cab.includes(` ${normalizarCabecalho(e)} `))) return 0;
  let melhor = 0;
  for (const sinonimo of REGRAS.colunas[campo]) {
    const s = normalizarCabecalho(sinonimo);
    if (cabecalho === s) return 3;
    if (cab.includes(` ${s} `)) melhor = 2;
  }
  return melhor;
}

function pareceEan(valores) {
  const preenchidos = valores.filter((v) => !vazio(v)).map(limparCodigo);
  if (!preenchidos.length) return false;
  return preenchidos.filter((v) => /^\d{8,14}$/.test(v)).length / preenchidos.length >= 0.6;
}

function pareceNome(valores) {
  const textos = valores.filter((v) => !vazio(v)).map(String);
  const letras = textos.filter((t) => paraNumero(t) === null && /[A-Za-zÀ-ÿ]/.test(t));
  if (!textos.length || letras.length / textos.length < 0.8) return 0;
  return letras.reduce((s, t) => s + t.length, 0) / letras.length;
}

export function detectarColunas(cabecalhos, linhas) {
  const usados = new Set();
  const mapa = Object.fromEntries(CAMPOS.map((c) => [c, null]));
  for (const campo of ORDEM_DETECCAO) {
    let melhor = null;
    let melhorPontos = 0;
    for (const cab of cabecalhos) {
      if (usados.has(cab)) continue;
      const p = pontos(normalizarCabecalho(cab), campo);
      if (p > melhorPontos) { melhor = cab; melhorPontos = p; }
    }
    if (melhor !== null) { mapa[campo] = melhor; usados.add(melhor); }
  }

  const amostra = linhas.slice(0, 200);
  const livres = cabecalhos.filter((c) => !usados.has(c));
  if (mapa.codigo_barras === null) {
    const cab = livres.find((c) => pareceEan(amostra.map((l) => l[c])));
    if (cab !== undefined) { mapa.codigo_barras = cab; usados.add(cab); livres.splice(livres.indexOf(cab), 1); }
  }
  if (mapa.nome === null && livres.length) {
    const notas = new Map(livres.map((c) => [c, pareceNome(amostra.map((l) => l[c]))]));
    const cab = livres.reduce((a, b) => (notas.get(b) > notas.get(a) ? b : a));
    if (notas.get(cab) > 0) mapa.nome = cab;
  }
  return mapa;
}

// --- Regras -----------------------------------------------------------------

export const opcoesPadrao = () => ({
  farmacia: false, palavras_remover: [], extra_proibidas: [], extra_conferir: [], extra_excecoes: [],
});

function grupos(chave, extra, explicacaoExtra) {
  const lista = REGRAS[chave].map((g) => ({ id: g.id, texto: g.explicacao, re: padrao(g.palavras), g }));
  if (extra.length) lista.push({ id: `${chave}_loja`, texto: explicacaoExtra, re: padrao(extra), g: {} });
  return lista;
}

export function decidir(linhas, colunas, opcoes = {}) {
  const op = { ...opcoesPadrao(), ...opcoes };
  const col = Object.fromEntries(CAMPOS.map((c) => [c, colunas[c] ?? null]));
  if (!col.nome) throw new Error("Não encontramos a coluna com o nome dos produtos.");

  const ctx = {
    col, op,
    proibidos: grupos("proibidos", op.extra_proibidas, "A loja marcou este tipo de item como proibido no iFood."),
    conferir: grupos("conferir", op.extra_conferir, "A loja marcou este tipo de item para conferir antes de vender."),
    excecoes: padrao([...REGRAS.excecoes, ...op.extra_excecoes]),
    remover: padrao(op.palavras_remover),
    servico: padrao(REGRAS.servico),
    acessorios: padrao([...REGRAS.conferir.filter((g) => g.id === "acessorio_fumo").flatMap((g) => g.palavras), ...op.extra_conferir]),
  };
  const avisos = REGRAS.avisos.map((g) => ({ texto: g.explicacao, re: padrao(g.palavras), exc: padrao(g.excecoes ?? []) }));

  const decisoes = linhas.map((linha) => {
    const nome = normalizar(linha[col.nome]);
    const estoque = col.estoque ? paraNumero(linha[col.estoque]) : null;
    const d = regra(linha, nome, estoque, ctx);
    if (d.situacao !== FORA && nome) {
      for (const a of avisos) if (casa(a.re, nome) && !casa(a.exc, nome)) d.avisos.push(a.texto);
    }
    return d;
  });

  codigos(linhas, decisoes, col);
  return decisoes;
}

const decisao = (situacao, regra, explicacao, extra = {}) =>
  ({ situacao, regra, explicacao, conferir: false, avisos: [], estoque: null, codigo: "", ...extra });

function regra(linha, nome, estoque, { col, op, proibidos, conferir, excecoes, remover, servico, acessorios }) {
  if (!nome) return decisao(FORA, "sem_nome", TEXTOS.sem_nome, { estoque });
  const excecao = casa(excecoes, nome);
  // "FILTRO PARA CIGARRO" é acessório, não cigarro: o trecho do acessório sai
  // do nome antes de procurar as palavras proibidas.
  const semAcessorio = acessorios ? nome.replace(new RegExp(acessorios.source, "g"), " ") : nome;
  if (!excecao) {
    for (const g of proibidos) if (casa(g.re, semAcessorio)) return decisao(FORA, g.id, g.texto, { estoque });
  }
  if (casa(remover, nome)) return decisao(FORA, "removido_loja", TEXTOS.removido_loja, { estoque });
  const avisos = [];
  if (!excecao) {
    for (const g of conferir) {
      if (!casa(g.re, nome)) continue;
      if (g.id === "medicamento" && op.farmacia) { avisos.push(g.g.explicacao_farmacia); break; }
      return decisao(INATIVO, g.id, g.texto, { conferir: true, estoque });
    }
  }
  if (casa(servico, nome)) return decisao(INATIVO, "servico", TEXTOS.servico, { avisos, estoque: col.estoque ? 0 : null });
  if (col.preco) {
    const preco = paraNumero(linha[col.preco]);
    if (preco === null || preco <= 0) return decisao(INATIVO, "sem_preco", TEXTOS.sem_preco, { conferir: true, avisos, estoque });
  }
  if (estoque !== null && estoque < 0) {
    return decisao(INATIVO, "estoque_negativo", TEXTOS.estoque_negativo, { conferir: true, avisos, estoque: 0 });
  }
  if (col.estoque && (estoque === null || estoque === 0)) {
    return decisao(INATIVO, "estoque_zero", TEXTOS.estoque_zero, { avisos, estoque: 0 });
  }
  return decisao(ATIVO, "ativo", TEXTOS.ativo, { avisos, estoque });
}

function codigos(linhas, decisoes, col) {
  if (!col.codigo_barras) return;
  linhas.forEach((linha, i) => {
    const d = decisoes[i];
    const barras = limparCodigo(linha[col.codigo_barras]);
    if (eanValido(barras)) d.codigo = barras;
    else if (d.situacao !== FORA) {
      d.avisos.push(barras ? TEXTOS.codigo_invalido : TEXTOS.sem_codigo);
      d.conferir = d.conferir || Boolean(barras);
    }
  });
  const contagem = new Map();
  for (const d of decisoes) {
    if (d.situacao !== FORA && eanValido(d.codigo)) contagem.set(d.codigo, (contagem.get(d.codigo) ?? 0) + 1);
  }
  for (const d of decisoes) {
    if (d.situacao !== FORA && (contagem.get(d.codigo) ?? 0) > 1) { d.avisos.push(TEXTOS.codigo_repetido); d.conferir = true; }
  }
}

export function resumir(decisoes) {
  const dentro = decisoes.filter((d) => d.situacao !== FORA);
  return {
    "Produtos lidos": decisoes.length,
    "Prontos para vender": decisoes.filter((d) => d.situacao === ATIVO).length,
    "Inativos": decisoes.filter((d) => d.situacao === INATIVO).length,
    "Fora do catálogo": decisoes.filter((d) => d.situacao === FORA).length,
    "Precisam de conferência": dentro.filter((d) => d.conferir).length,
    "Com avisos": dentro.filter((d) => d.avisos.length).length,
  };
}
