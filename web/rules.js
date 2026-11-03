// Versão em JavaScript das regras de ifood_cleaner/rules.py, para a demo web.
// Roda 100% no navegador: a planilha nunca sai do aparelho de quem usa.
// Os testes em web/rules.test.mjs cobrem os mesmos casos dos testes Python.

// Fonte: blog oficial de parceiros do iFood (16/02/2026). Lista completa no
// Portal do Parceiro, em Políticas > Produtos proibidos e ilícitos.
export const PROIBIDOS_IFOOD = [
  "CIGARRO", "CIGARRILHA", "CHARUTO", "TABACO", "FUMO", "PALHEIRO", "RAPÉ",
  "NICOTINA", "CIGARRO ELETRÔNICO", "VAPE", "VAPER", "PUFF DESCARTÁVEL",
  "NARGUILÉ", "NARGUILE", "ARGUILE", "HOOKAH", "ESSÊNCIA PARA NARGUILÉ",
  "IGNITE", "ELFBAR", "ELF BAR", "JUUL",
];
export const REVISAR = ["SEDA", "PITEIRA", "FILTRO SLIM", "FILTRO EXTRA SLIM", "FILTRO PARA CIGARRO",
  "TABACARIA", "DICHAVADOR", "BOLADOR", "CARVÃO PARA NARGUILÉ"];
export const EXCECOES = ["SHAMPOO", "CONDICIONADOR", "CREME", "SABONETE", "FIO DENTAL",
  "CHOCOLATE", "BALA", "DOCE"];
export const SERVICO = ["TAXA", "VALE", "AVULSO"];

export function config(extra = {}) {
  return {
    columns: {
      nome: "Descrição", estoque: "Estoque", codigo_barras: "Código de Barras",
      codigo_plu: "Código Plu", status: "Status", canal: "Canal",
    },
    canal_padrao: "iFood App",
    status_ativo: "Ativo",
    status_inativo: "Inativo",
    aplicar_politica_ifood: true,
    palavras_proibidas_ifood: [...PROIBIDOS_IFOOD],
    palavras_revisar: [...REVISAR],
    excecoes: [...EXCECOES],
    palavras_servico: [...SERVICO],
    palavras_remover: [],
    extra_proibidas: [],
    extra_revisar: [],
    extra_excecoes: [],
    ...extra,
  };
}

export const REGRAS = {
  proibido: "Proibido pelo iFood (tabaco ou nicotina)",
  revisar: "Acessório de fumo: inativado, revisar no Portal do Parceiro",
  removido: "Removido pela regra da loja",
  servico: "Item de serviço: inativado e zerado",
  negativo: "Estoque negativo: zerado e inativado (conferir)",
  zerado: "Sem estoque: inativado",
  ativo: "Ativo",
};
export const PEDEM_CONFERENCIA = new Set([REGRAS.revisar, REGRAS.negativo]);

export function normalizar(texto) {
  if (texto === null || texto === undefined) return "";
  return String(texto).normalize("NFKD").replace(/[̀-ͯ]/g, "")
    .replace(/[^\x00-\x7F]/g, "").toUpperCase().split(/\s+/).filter(Boolean).join(" ");
}

export function padrao(palavras) {
  const termos = [...new Set(palavras.map(normalizar).filter(Boolean))]
    .sort((a, b) => b.length - a.length)
    .map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  return termos.length ? new RegExp(`\\b(?:${termos.join("|")})S?\\b`) : /(?!x)x/;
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

export function limpar(linhas, cfg = config()) {
  const c = cfg.columns;
  if (linhas.length) {
    const faltando = [c.nome, c.estoque].filter((col) => !(col in linhas[0]));
    if (faltando.length) throw new Error(`Colunas obrigatórias não encontradas: ${faltando.join(", ")}`);
  }
  const re = {
    excecao: padrao([...cfg.excecoes, ...cfg.extra_excecoes]),
    proibido: padrao(cfg.aplicar_politica_ifood ? [...cfg.palavras_proibidas_ifood, ...cfg.extra_proibidas] : []),
    revisar: padrao([...cfg.palavras_revisar, ...cfg.extra_revisar]),
    removido: padrao(cfg.palavras_remover),
    servico: padrao(cfg.palavras_servico),
  };

  const catalogo = [], proibidos = [], removidos = [];
  const resumo = {
    "Total lido": linhas.length, "Ativos": 0, "Inativados por estoque zero": 0,
    "Estoque negativo (conferir)": 0, "Itens de serviço inativados": 0,
    "Acessórios para revisar": 0, "Proibidos pelo iFood": 0, "Removidos pela loja": 0,
    "Código PLU no lugar do de barras": 0, "Sem nenhum código": 0,
  };
  const contador = {
    ativo: "Ativos", zerado: "Inativados por estoque zero", negativo: "Estoque negativo (conferir)",
    servico: "Itens de serviço inativados", revisar: "Acessórios para revisar",
    proibido: "Proibidos pelo iFood", removido: "Removidos pela loja",
  };

  for (const original of linhas) {
    const item = { ...original };
    const nome = normalizar(item[c.nome]);
    const excecao = re.excecao.test(nome);
    // "FILTRO PARA CIGARRO" é acessório, não cigarro: o trecho que casou com a
    // lista de revisão sai do nome antes de testar a lista de proibidos.
    const semAcessorio = nome.replace(new RegExp(re.revisar.source, "g"), " ");
    let estoque = paraNumero(item[c.estoque]);

    let regra;
    if (!excecao && re.proibido.test(semAcessorio)) regra = "proibido";
    else if (!excecao && re.revisar.test(nome)) regra = "revisar";
    else if (re.removido.test(nome)) regra = "removido";
    else if (re.servico.test(nome)) regra = "servico";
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
      if (plu) { codigo = plu; origem = "código PLU"; } else origem = "sem código";
    }
    item[c.codigo_barras] = codigo ?? "";
    item["Regra aplicada"] = REGRAS[regra];
    item["Origem do código"] = origem;

    resumo[contador[regra]]++;
    if (regra === "proibido") { proibidos.push(item); continue; }
    if (regra === "removido") { removidos.push(item); continue; }
    catalogo.push(item);
    if (origem === "código PLU") resumo["Código PLU no lugar do de barras"]++;
    if (origem === "sem código") resumo["Sem nenhum código"]++;
  }
  return { catalogo, proibidos, removidos, resumo };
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
  ["Cigarro Box 20un", 30, "7890000000055", "2001"],
  ["Vape Descartável Menta", 6, "", "2002"],
  ["Narguilé Pequeno", 2, "", "2003"],
  ["Seda Slim 50 Folhas", 25, "7890000000062", "2004"],
  ["Piteira de Papel", 18, "", "2005"],
  ["Shampoo Seda 325ml", 9, "7890000000079", "1008"],
  ["Isqueiro Grande", 20, "7890000000086", "1009"],
].map(([d, e, b, p]) => ({ "Descrição": d, "Estoque": e, "Código de Barras": b, "Código Plu": p }));
