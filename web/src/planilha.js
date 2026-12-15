// Leitura e escrita de planilhas no navegador (SheetJS).
import * as XLSX from "@e965/xlsx";
import { FORA, INATIVO, resumir } from "./motor.js";

// CSV de sistema brasileiro muitas vezes vem em Latin-1, não em UTF-8.
function decodificar(buffer) {
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(buffer);
  } catch {
    return new TextDecoder("windows-1252").decode(buffer);
  }
}

export async function lerArquivo(arquivo) {
  const buffer = await arquivo.arrayBuffer();
  const csv = /\.(csv|txt)$/i.test(arquivo.name);
  // No CSV, raw mantém tudo como texto: 0036000291452 não perde o zero.
  const wb = csv
    ? XLSX.read(decodificar(buffer).replace(/^﻿/, ""), { type: "string", raw: true })
    : XLSX.read(buffer, { type: "array" });
  const ws = wb.Sheets[wb.SheetNames[0]];
  // raw: true devolve números como números, e não como "7,89E+12" formatado.
  const linhas = XLSX.utils.sheet_to_json(ws, { defval: "", raw: true });
  const cabecalhos = (XLSX.utils.sheet_to_json(ws, { header: 1, range: 0, raw: true })[0] ?? [])
    .map((c) => String(c ?? "").trim()).filter(Boolean);
  const todos = linhas.length ? Object.keys(linhas[0]) : cabecalhos;
  return { nome: arquivo.name.replace(/\.[^.]+$/, ""), cabecalhos: todos, linhas };
}

// Mesmo formato da versão Python: colunas originais + explicações.
export function montarResultado(linhas, cabecalhos, colunas, decisoes) {
  const status = colunas.status || "Status";
  const catalogo = [];
  const fora = [];
  linhas.forEach((linha, i) => {
    const d = decisoes[i];
    if (d.situacao === FORA) {
      fora.push({ ...linha, Motivo: d.explicacao });
      return;
    }
    const nova = { ...linha, [status]: d.situacao === INATIVO ? "Inativo" : "Ativo" };
    if (colunas.estoque) nova[colunas.estoque] = d.estoque;
    if (colunas.codigo_barras) nova[colunas.codigo_barras] = d.codigo;
    nova["O que fizemos"] = d.explicacao;
    nova["Atenção"] = d.avisos.join(" ");
    nova["Conferir"] = d.conferir ? "Sim" : "";
    catalogo.push(nova);
  });
  const ordem = [...cabecalhos, ...(cabecalhos.includes(status) ? [] : [status]), "O que fizemos", "Atenção", "Conferir"];
  return { catalogo, fora, ordem, resumo: resumir(decisoes) };
}

function aba(wb, dados, nome, ordem) {
  const ws = XLSX.utils.json_to_sheet(dados, ordem ? { header: ordem } : undefined);
  const chaves = ordem ?? Object.keys(dados[0] ?? {});
  ws["!cols"] = chaves.map((k) => ({
    wch: Math.min(60, Math.max(String(k).length, ...dados.map((d) => String(d[k] ?? "").length)) + 2),
  }));
  XLSX.utils.book_append_sheet(wb, ws, nome);
}

export function baixar(resultado, cabecalhos, nome) {
  const wb = XLSX.utils.book_new();
  aba(wb, resultado.catalogo, "Catálogo", resultado.ordem);
  aba(wb, Object.entries(resultado.resumo).map(([Indicador, Quantidade]) => ({ Indicador, Quantidade })), "Resumo");
  if (resultado.fora.length) aba(wb, resultado.fora, "Fora do catálogo", [...cabecalhos, "Motivo"]);
  XLSX.writeFile(wb, `${nome}_ifood.xlsx`);
}
