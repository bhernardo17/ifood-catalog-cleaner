// node --test web/  — garante que a versão web segue as mesmas regras da versão Python.
import { test } from "node:test";
import assert from "node:assert/strict";
import { limpar, codigoValido, paraNumero, normalizar, EXEMPLO } from "./rules.js";

const item = (d, e, b = "", p = "") =>
  ({ "Descrição": d, "Estoque": e, "Código de Barras": b, "Código Plu": p });
const achar = (res, nome) => res.catalogo.find((i) => i["Descrição"] === nome);

test("estoque positivo fica ativo com canal iFood App", () => {
  const r = achar(limpar([item("Refri", 10, "789")]), "Refri");
  assert.equal(r.Status, "Ativo");
  assert.equal(r.Canal, "iFood App");
});

test("estoque zero fica inativo", () => {
  assert.equal(achar(limpar([item("Água", 0, "789")]), "Água").Status, "Inativo");
});

test("estoque negativo é zerado, inativado e marcado", () => {
  const r = achar(limpar([item("Cerveja", -3, "789")]), "Cerveja");
  assert.equal(r.Estoque, 0);
  assert.equal(r.Status, "Inativo");
  assert.match(r["Regra aplicada"], /conferir/);
});

for (const nome of ["TAXA DE ENTREGA", "Vale Presente", "Gelo avulso"]) {
  test(`serviço inativado e zerado: ${nome}`, () => {
    const r = achar(limpar([item(nome, 5, "", "9")]), nome);
    assert.equal(r.Status, "Inativo");
    assert.equal(r.Estoque, 0);
  });
}

for (const nome of ["COPÃO Gin", "Copao Whisky", "copão vodka"]) {
  test(`removido com ou sem acento: ${nome}`, () => {
    const res = limpar([item(nome, 8, "", "9")]);
    assert.equal(res.catalogo.length, 0);
    assert.equal(res.removidos.length, 1);
  });
}

test("palavra-chave não casa dentro de outra palavra", () => {
  assert.equal(achar(limpar([item("Vinho Valentim", 6, "789")]), "Vinho Valentim").Status, "Ativo");
});

test("sem código de barras usa PLU", () => {
  const res = limpar([item("Salgadinho", 12, "", "1004"), item("Chiclete", 4, "0", "1005")]);
  assert.equal(achar(res, "Salgadinho")["Código de Barras"], "1004");
  assert.equal(achar(res, "Chiclete")["Origem do código"], "código PLU");
});

test("colunas obrigatórias ausentes geram erro", () => {
  assert.throws(() => limpar([{ Produto: "x" }]));
});

test("códigos e números", () => {
  assert.equal(codigoValido("7891234567890.0"), "7891234567890");
  assert.equal(codigoValido("7.89E+12"), null);
  assert.equal(codigoValido("000"), null);
  assert.equal(paraNumero("1.234,5"), 1234.5);
  assert.equal(paraNumero("abc"), 0);
  assert.equal(normalizar("  Copão "), "COPAO");
});

test("exemplo gera o mesmo resumo da versão Python", () => {
  assert.deepEqual(limpar(EXEMPLO).resumo, {
    "Total lido": 13, "Ativos": 5, "Inativados por estoque zero": 2,
    "Estoque negativo (conferir)": 1, "Itens de serviço inativados": 3, "Removidos": 2,
    "Código PLU no lugar do de barras": 6, "Sem nenhum código": 1,
  });
});
