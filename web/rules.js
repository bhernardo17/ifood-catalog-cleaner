// Versão em JavaScript das regras de ifood_cleaner/rules.py, para a demo web.
// Roda 100% no navegador: a planilha nunca sai do aparelho de quem usa.
// Os testes em web/rules.test.mjs cobrem os mesmos casos dos testes Python.

export const PADRAO = {
  columns: {
    nome: "Descrição",
    estoque: "Estoque",
    codigo_barras: "Código de Barras",
    codigo_plu: "Código Plu",
    status: "Status",
    canal: "Canal",
  },
  canal_padrao: "iFood App",
  status_ativo: "Ativo",
  status_inativo: "Inativo",
  palavras_servico: ["TAXA", "VALE", "AVULSO"],
  palavras_remover: ["COPÃO"],
};

export const REGRAS = {
  removido: "Removido do catálogo",
  servico: "Item de serviço: inativado e zerado",
  negativo: "Estoque negativo: zerado e inativado (conferir)",
  zerado: "Sem estoque: inativado",
  ativo: "Ativo",
};

export function normalizar(texto) {
  if (texto === null || texto === undefined) return "";
  return String(texto).normalize("NFKD").replace(/[̀-ͯ]/g, "")
    .replace(/[^\x00-\x7F]/g, "").toUpperCase().trim();
}

function padrao(palavras) {
  const termos = palavras.filter(Boolean)
    .map((p) => normalizar(p).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  return termos.length ? new RegExp(`\\b(?:${termos.join("|")})\\b`) : /(?!x)x/;
}

export function codigoValido(valor) {
  let texto = normalizar(valor);
  if (texto.endsWith(".0")) texto = texto.slice(0, -2);
  if (!/^\d+$/.test(texto) || /^0+$/.test(texto)) return null;
  return texto;
}

export function paraNumero(valor) {
  if (valor === null || valor === undefined || valor === "") return 0;
  if (typeof valor === "number") return Number.isFinite(valor) ? valor : 0;
  let texto = String(valor).trim();
  if (texto.includes(",")) texto = texto.replace(/\./g, "").replace(",", ".");
  const n = Number(texto);
  return Number.isFinite(n) ? n : 0;
}

export function limpar(linhas, cfg = PADRAO) {
  const c = cfg.columns;
  if (linhas.length) {
    const faltando = [c.nome, c.estoque].filter((col) => !(col in linhas[0]));
    if (faltando.length) throw new Error(`Colunas obrigatórias não encontradas: ${faltando.join(", ")}`);
  }
  const reRemover = padrao(cfg.palavras_remover);
  const reServico = padrao(cfg.palavras_servico);

  const catalogo = [];
  const removidos = [];
  const resumo = {
    "Total lido": linhas.length, "Ativos": 0, "Inativados por estoque zero": 0,
    "Estoque negativo (conferir)": 0, "Itens de serviço inativados": 0, "Removidos": 0,
    "Código PLU no lugar do de barras": 0, "Sem nenhum código": 0,
  };

  for (const original of linhas) {
    const item = { ...original };
    const nome = normalizar(item[c.nome]);
    let estoque = paraNumero(item[c.estoque]);

    let regra;
    if (reRemover.test(nome)) regra = "removido";
    else if (reServico.test(nome)) regra = "servico";
    else if (estoque < 0) regra = "negativo";
    else if (estoque === 0) regra = "zerado";
    else regra = "ativo";

    if (regra === "servico" || regra === "negativo") estoque = 0;
    item[c.estoque] = estoque;
    item[c.status] = regra === "ativo" ? cfg.status_ativo : cfg.status_inativo;
    item[c.canal] = cfg.canal_padrao;

    let codigo = codigoValido(item[c.codigo_barras]);
    let origem = "código de barras";
    if (!codigo) {
      const plu = normalizar(item[c.codigo_plu]).replace(/\.0$/, "");
      if (plu) { codigo = plu; origem = "código PLU"; }
      else origem = "sem código";
    }
    item[c.codigo_barras] = codigo ?? "";
    item["Regra aplicada"] = REGRAS[regra];
    item["Origem do código"] = origem;

    if (regra === "removido") { removidos.push(item); resumo["Removidos"]++; continue; }
    catalogo.push(item);
    if (regra === "ativo") resumo["Ativos"]++;
    if (regra === "zerado") resumo["Inativados por estoque zero"]++;
    if (regra === "negativo") resumo["Estoque negativo (conferir)"]++;
    if (regra === "servico") resumo["Itens de serviço inativados"]++;
    if (origem === "código PLU") resumo["Código PLU no lugar do de barras"]++;
    if (origem === "sem código") resumo["Sem nenhum código"]++;
  }
  return { catalogo, removidos, resumo };
}

// Mesmos dados fictícios de examples/gerar_exemplo.py
export const EXEMPLO = [
  ["Refrigerante Cola 2L", 24, "7890000000017", "1001"],
  ["Água Mineral 500ml", 0, "7890000000024", "1002"],
  ["Cerveja Lata 350ml", -3, "7890000000031", "1003"],
  ["Salgadinho Queijo 90g", 12, "", "1004"],
  ["Chiclete Menta", 40, "0", "1005"],
  ["TAXA DE ENTREGA", 5, "", "9001"],
  ["Vale Presente R$50", 2, "", "9002"],
  ["Gelo Avulso", 10, "", "9003"],
  ["COPÃO Gin Tônica", 8, "", "9004"],
  ["Copao Whisky Energético", 3, "", "9005"],
  ["Vinho Valentim Tinto", 6, "7890000000048", "1006"],
  ["Isqueiro Pequeno", 15, "7.89E+12", "1007"],
  ["Energético 473ml", 0, "", ""],
].map(([d, e, b, p]) => ({ "Descrição": d, "Estoque": e, "Código de Barras": b, "Código Plu": p }));
