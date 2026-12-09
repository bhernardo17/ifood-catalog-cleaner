// Os mesmos casos dos testes Python (tests/casos.json). Se os dois passam,
// a ferramenta web e a linha de comando decidem igual.
import { describe, expect, test } from "vitest";
import CASOS from "../../tests/casos.json";
import { decidir, detectarColunas, eanValido, paraNumero, resumir } from "./motor.js";
import { EXEMPLO } from "./exemplo.js";

describe("detecção de colunas", () => {
  for (const caso of CASOS.deteccao) {
    test(caso.caso, () => {
      const linhas = (caso.linhas ?? []).map((l) => Object.fromEntries(caso.cabecalhos.map((c, i) => [c, l[i]])));
      expect(detectarColunas(caso.cabecalhos, linhas)).toEqual(caso.esperado);
    });
  }
});

describe("regras", () => {
  for (const caso of CASOS.regras) {
    test(`${caso.nome || "(vazio)"} -> ${caso.regra}`, () => {
      const colunas = {
        nome: "Nome", estoque: "Estoque", preco: "preco" in caso ? "Preço" : null,
        codigo_barras: "codigo" in caso ? "EAN" : null, codigo_interno: null, status: null,
      };
      const linha = { Nome: caso.nome, Estoque: caso.estoque, "Preço": caso.preco, EAN: caso.codigo };
      const [d] = decidir([linha], colunas, { farmacia: caso.farmacia ?? false, palavras_remover: caso.remover ?? [] });
      expect([d.regra, d.situacao]).toEqual([caso.regra, caso.situacao]);
      expect(d.conferir).toBe(caso.conferir ?? false);
      if ("estoque_final" in caso) expect(d.estoque).toBe(caso.estoque_final);
      if ("codigo_final" in caso) expect(d.codigo).toBe(caso.codigo_final);
      const esperados = caso.avisos_com ?? [];
      expect(d.avisos).toHaveLength(esperados.length);
      for (const trecho of esperados) expect(d.avisos.some((a) => a.includes(trecho))).toBe(true);
    });
  }

  test("código repetido pede conferência", () => {
    const linhas = CASOS.repetidos.linhas.map(([Nome, Estoque, EAN]) => ({ Nome, Estoque, EAN }));
    const ds = decidir(linhas, { nome: "Nome", estoque: "Estoque", codigo_barras: "EAN" });
    expect(ds.map((d) => d.conferir)).toEqual(CASOS.repetidos.conferir);
  });
});

test("números em formato brasileiro", () => {
  expect([paraNumero("1.234,56"), paraNumero("R$ 9,90"), paraNumero("abc"), paraNumero(""), paraNumero(7)])
    .toEqual([1234.56, 9.9, null, null, 7]);
});

test("dígito verificador do EAN", () => {
  expect(["7891149103102", "7891149103103", "96385074", "0000000000000", "7.89E+12"].map(eanValido))
    .toEqual([true, false, true, false, false]);
});

test("o exemplo da web dá o mesmo resumo da linha de comando", () => {
  const cab = Object.keys(EXEMPLO[0]);
  const ds = decidir(EXEMPLO, detectarColunas(cab, EXEMPLO));
  expect(resumir(ds)).toEqual({
    "Produtos lidos": 20, "Prontos para vender": 10, "Inativos": 7, "Fora do catálogo": 3,
    "Precisam de conferência": 8, "Com avisos": 8,
  });
});
