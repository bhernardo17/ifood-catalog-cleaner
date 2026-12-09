import { REGRAS } from "./motor.js";

const exemplos = (grupo, n = 6) => grupo.palavras.slice(0, n).map((p) => p.toLowerCase()).join(", ");
const grupo = (chave, id) => REGRAS[chave].find((g) => g.id === id);

export default function Regras() {
  return (
    <section id="regras" className="regras">
      <h2>As regras</h2>
      <p className="sub">Cada produto recebe a primeira regra que se encaixa, nesta ordem.</p>

      <h3>Sai do catálogo</h3>
      <ul className="rules">
        <li className="panel"><b>Tabaco e nicotina</b><p>Ex.: {exemplos(grupo("proibidos", "tabaco"))}.</p></li>
        <li className="panel"><b>Armas e munições</b><p>Ex.: {exemplos(grupo("proibidos", "armas"), 4)}.</p></li>
        <li className="panel"><b>Fogos de artifício</b><p>Ex.: {exemplos(grupo("proibidos", "fogos"), 5)}.</p></li>
        <li className="panel"><b>O que a loja escolher</b><p>Opcional: palavras que você define, para itens que não quer vender pelo app.</p></li>
      </ul>

      <h3>Fica inativo para você conferir</h3>
      <ul className="rules">
        <li className="panel"><b>Acessórios de fumo</b><p>Seda, piteira, filtro. Não estão na lista resumida do iFood, mas podem ser barrados.</p></li>
        <li className="panel"><b>Velas com faísca</b><p>Vela estrelinha e parecidas podem contar como fogos de artifício.</p></li>
        <li className="panel"><b>Remédios</b><p>Em loja que não é farmácia, ficam inativos. Em farmácia, seguem ativos com um aviso.</p></li>
        <li className="panel"><b>Sem preço</b><p>Preço vazio ou zero: não dá para vender até preencher.</p></li>
        <li className="panel"><b>Estoque negativo</b><p>Quase sempre erro de lançamento no caixa. Vira zero.</p></li>
      </ul>

      <h3>Fica inativo</h3>
      <ul className="rules">
        <li className="panel"><b>Sem estoque</b><p>Volta a vender quando chegar reposição.</p></li>
        <li className="panel"><b>Controle do caixa</b><p>Taxa, vale e avulso não são produtos. Estoque vai a zero.</p></li>
      </ul>

      <h3>Avisos, sem mudar nada</h3>
      <ul className="rules">
        <li className="panel"><b>Bebida alcoólica</b><p>Lembra que a venda é proibida para menores de 18 anos.</p></li>
        <li className="panel"><b>Código de barras</b><p>Confere o dígito verificador, pega o 7.89E+12 do Excel e códigos repetidos.</p></li>
        <li className="panel"><b>Sem falso positivo</b><p>Shampoo Seda, filtro de café e chocolate cigarrinho passam direto.</p></li>
      </ul>
      <p className="aviso">
        A política do iFood pode mudar. A lista completa e atualizada fica no Portal do Parceiro, em
        Políticas &gt; Produtos proibidos e ilícitos.
      </p>
    </section>
  );
}
