// node --test web/rules.test.mjs — garante que a versão web segue as mesmas regras da versão Python.
import { test } from "node:test";
import assert from "node:assert/strict";
import { limpar, config, codigoValido, paraNumero, normalizar, EXEMPLO } from "./rules.js";

const item = (d, e, b = "789", p = "1") =>
  ({ "Descrição": d, "Estoque": e, "Código de Barras": b, "Código Plu": p });
const achar = (res, nome) => res.catalogo.find((i) => i["Descrição"] === nome);

for (const nome of ["Cigarro Box 20un", "CIGARROS MAÇO", "Charuto Cubano", "Fumo de Rolo",
  "Vape Descartável Menta", "Cigarro Eletrônico Pod", "Narguilé Pequeno", "Ignite V50", "Tabaco para Enrolar"]) {
  test(`proibido pelo iFood: ${nome}`, () => {
    const res = limpar([item(nome, 10)]);
    assert.equal(res.catalogo.length, 0);
    assert.equal(res.proibidos.length, 1);
  });
}

for (const nome of ["Seda Slim 50 Folhas", "SEDAS KING SIZE", "Piteira de Papel", "Filtro Slim 150un"]) {
  test(`acessório para revisar: ${nome}`, () => {
    const r = achar(limpar([item(nome, 25)]), nome);
    assert.equal(r.Status, "Inativo");
    assert.equal(r.Estoque, 25);
    assert.match(r["Regra aplicada"], /revisar/);
  });
}

for (const nome of ["Filtro para Cigarro 100un", "Carvão para Narguilé 1kg"]) {
  test(`acessório com palavra proibida no nome vai para revisar: ${nome}`, () => {
    const res = limpar([item(nome, 7)]);
    assert.equal(res.proibidos.length, 0);
    assert.match(achar(res, nome)["Regra aplicada"], /revisar/);
  });
}

test("kit com acessório e cigarro continua proibido", () => {
  assert.equal(limpar([item("Kit Seda e Cigarro", 2)]).proibidos.length, 1);
});

for (const nome of ["Shampoo Seda 325ml", "Chocolate Cigarrinho", "Filtro de Café 103",
  "Essência de Baunilha", "Isqueiro Grande"]) {
  test(`produto comum continua ativo: ${nome}`, () => {
    assert.equal(achar(limpar([item(nome, 5)]), nome).Status, "Ativo");
  });
}

test("extras acrescentam às listas padrão", () => {
  const res = limpar([item("Pod Menta", 3), item("Seda Dental", 3), item("Cigarro Box", 3)],
    config({ extra_proibidas: ["POD"], extra_excecoes: ["SEDA DENTAL"] }));
  assert.deepEqual(res.proibidos.map((i) => i["Descrição"]).sort(), ["Cigarro Box", "Pod Menta"]);
  assert.equal(achar(res, "Seda Dental").Status, "Ativo");
});

test("sem perfil, nada é removido pela loja; com perfil, COPÃO sai", () => {
  assert.equal(achar(limpar([item("COPÃO Gin", 8)]), "COPÃO Gin").Status, "Ativo");
  const res = limpar([item("copão vodka", 8)], config({ palavras_remover: ["COPÃO"] }));
  assert.equal(res.removidos.length, 1);
});

test("estoque e itens de serviço", () => {
  const res = limpar([item("Refri", 10), item("Água", 0), item("Cerveja", -3), item("TAXA DE ENTREGA", 5),
    item("Vinho Valentim", 6)]);
  assert.equal(achar(res, "Refri").Status, "Ativo");
  assert.equal(achar(res, "Refri").Canal, "iFood App");
  assert.equal(achar(res, "Água").Status, "Inativo");
  assert.equal(achar(res, "Cerveja").Estoque, 0);
  assert.match(achar(res, "Cerveja")["Regra aplicada"], /conferir/);
  assert.equal(achar(res, "TAXA DE ENTREGA").Estoque, 0);
  assert.equal(achar(res, "Vinho Valentim").Status, "Ativo");
});

test("sem código de barras usa PLU", () => {
  const res = limpar([item("Salgadinho", 12, "", "1004"), item("Chiclete", 4, "0", "1005")]);
  assert.equal(achar(res, "Salgadinho")["Código de Barras"], "1004");
  assert.equal(achar(res, "Chiclete")["Origem do código"], "código PLU");
});

test("colunas obrigatórias ausentes geram erro", () => {
  assert.throws(() => limpar([{ Produto: "x" }]));
});

test("códigos, números e normalização", () => {
  assert.equal(codigoValido("7891234567890.0"), "7891234567890");
  assert.equal(codigoValido("7.89E+12"), null);
  assert.equal(codigoValido("000"), null);
  assert.equal(paraNumero("1.234,5"), 1234.5);
  assert.equal(paraNumero("abc"), 0);
  assert.equal(normalizar("  Copão   Gin "), "COPAO GIN");
});

// Valores conferidos rodando a versão Python (ifood-cleaner) no mesmo exemplo
const RESUMO_GERAL = {
  "Total lido": 20, "Ativos": 9, "Inativados por estoque zero": 2, "Estoque negativo (conferir)": 1,
  "Itens de serviço inativados": 3, "Acessórios para revisar": 2, "Proibidos pelo iFood": 3,
  "Removidos pela loja": 0, "Código PLU no lugar do de barras": 9, "Sem nenhum código": 1,
};

test("exemplo gera o mesmo resumo da versão Python, sem perfil", () => {
  assert.deepEqual(limpar(EXEMPLO).resumo, RESUMO_GERAL);
});

test("exemplo gera o mesmo resumo da versão Python, com o perfil de conveniência", () => {
  assert.deepEqual(limpar(EXEMPLO, config({ palavras_remover: ["COPÃO"] })).resumo, {
    ...RESUMO_GERAL, "Ativos": 7, "Removidos pela loja": 2, "Código PLU no lugar do de barras": 7,
  });
});
