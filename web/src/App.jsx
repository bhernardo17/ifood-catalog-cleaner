import { useMemo, useRef, useState } from "react";
import { ATIVO, CAMPOS, FORA, decidir, detectarColunas } from "./motor.js";
// A biblioteca de planilhas é grande: só carrega quando alguém envia ou baixa um arquivo.
const planilhas = () => import("./planilha.js");
import { EXEMPLO } from "./exemplo.js";
import Regras from "./Regras.jsx";

const ROTULOS = {
  nome: ["Nome do produto", "Obrigatório"],
  preco: ["Preço de venda", "Produto sem preço fica inativo"],
  estoque: ["Estoque", "Estoque zero ou negativo fica inativo"],
  codigo_barras: ["Código de barras", "Conferimos o dígito verificador"],
  codigo_interno: ["Código interno", "Só para você se achar; não mudamos"],
  status: ["Status", "Se não tiver, criamos uma coluna"],
};
const LIMITE = 300;

export default function App() {
  const [planilha, setPlanilha] = useState(null);
  const [colunas, setColunas] = useState(null);
  const [farmacia, setFarmacia] = useState(false);
  const [remover, setRemover] = useState("");
  const [resultado, setResultado] = useState(null);
  const [filtro, setFiltro] = useState("conferir");
  const [erro, setErro] = useState("");
  const [arrastando, setArrastando] = useState(false);
  const topo = useRef(null);

  function carregar(dados) {
    setErro("");
    if (!dados.linhas.length) {
      setErro("Não encontramos produtos nessa planilha. Confira se é o arquivo certo e se os produtos estão na primeira aba.");
      return;
    }
    setPlanilha(dados);
    setColunas(detectarColunas(dados.cabecalhos, dados.linhas));
    setResultado(null);
    requestAnimationFrame(() => topo.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
  }

  async function abrir(arquivo) {
    if (!arquivo) return;
    try {
      const { lerArquivo } = await planilhas();
      carregar(await lerArquivo(arquivo));
    } catch {
      setErro("Não conseguimos ler esse arquivo. Envie uma planilha .xlsx, .xls ou .csv.");
    }
  }

  async function limpar() {
    const opcoes = {
      farmacia,
      palavras_remover: remover.split(",").map((s) => s.trim()).filter(Boolean),
    };
    const decisoes = decidir(planilha.linhas, colunas, opcoes);
    const { montarResultado } = await planilhas();
    const res = montarResultado(planilha.linhas, planilha.cabecalhos, colunas, decisoes);
    res.itens = planilha.linhas.map((linha, i) => ({ nome: linha[colunas.nome], ...decisoes[i] }));
    setResultado(res);
    setFiltro(res.resumo["Precisam de conferência"] ? "conferir" : "todos");
    requestAnimationFrame(() => topo.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
  }

  function recomecar() {
    setPlanilha(null);
    setColunas(null);
    setResultado(null);
  }

  return (
    <>
      <div className="wrap">
        <header>
          <div className="eyebrow">Mercado · conveniência · farmácia · pet shop</div>
          <h1>Do caos da planilha ao <em>catálogo do iFood</em>.</h1>
          <p className="lead">
            Envie a planilha de produtos que o sistema da sua loja exporta, do jeito que ela vier.
            A ferramenta encontra as colunas, tira o que o iFood não permite, separa o que precisa
            de atenção e explica cada mudança.
          </p>
          <nav className="links">
            <a href="https://github.com/bhernardo17/ifood-catalog-cleaner">Código no GitHub</a>
            <a href="#regras">Como as regras funcionam</a>
          </nav>
        </header>

        <div ref={topo} className="ancora" />

        {!planilha && (
          <section
            className={`panel drop ${arrastando ? "over" : ""}`}
            aria-label="Enviar planilha"
            onDragOver={(e) => { e.preventDefault(); setArrastando(true); }}
            onDragLeave={() => setArrastando(false)}
            onDrop={(e) => { e.preventDefault(); setArrastando(false); abrir(e.dataTransfer.files[0]); }}
          >
            <Passos atual={1} />
            <p><strong>Arraste a planilha de produtos</strong> (.xlsx, .xls ou .csv) ou escolha uma opção</p>
            <div className="actions">
              <label className="btn primary" htmlFor="arquivo">Escolher planilha</label>
              <input id="arquivo" type="file" accept=".xlsx,.xls,.csv" hidden onChange={(e) => abrir(e.target.files[0])} />
              <button type="button" onClick={() => carregar({ nome: "mercadinho_exemplo", cabecalhos: Object.keys(EXEMPLO[0]), linhas: EXEMPLO })}>
                Testar com um mercadinho de exemplo
              </button>
            </div>
            <p className="privacy">Tudo acontece no seu navegador. A planilha não é enviada para nenhum servidor.</p>
            {erro && <p className="error" role="alert">{erro}</p>}
          </section>
        )}

        {planilha && !resultado && (
          <Colunas
            planilha={planilha} colunas={colunas} setColunas={setColunas}
            farmacia={farmacia} setFarmacia={setFarmacia}
            remover={remover} setRemover={setRemover}
            onLimpar={limpar} onVoltar={recomecar}
          />
        )}

        {resultado && (
          <Resultado
            resultado={resultado} filtro={filtro} setFiltro={setFiltro}
            onBaixar={async () => (await planilhas()).baixar(resultado, planilha.cabecalhos, planilha.nome)}
            onColunas={() => setResultado(null)} onRecomecar={recomecar}
          />
        )}

        <Regras />
      </div>
      <footer>
        <div className="wrap">
          Feito por <a href="https://www.linkedin.com/in/bhernardo-ramos-vieira">Bhernardo Ramos Vieira</a>.
          A mesma lógica roda na linha de comando em Python; as duas versões passam pelos mesmos casos de teste.
        </div>
      </footer>
    </>
  );
}

function Passos({ atual }) {
  const passos = ["Enviar planilha", "Conferir colunas", "Ver resultado"];
  return (
    <ol className="passos" aria-label="Etapas">
      {passos.map((p, i) => (
        <li key={p} className={i + 1 === atual ? "atual" : i + 1 < atual ? "feito" : ""} aria-current={i + 1 === atual ? "step" : undefined}>
          <span>{i + 1}</span>{p}
        </li>
      ))}
    </ol>
  );
}

function Colunas({ planilha, colunas, setColunas, farmacia, setFarmacia, remover, setRemover, onLimpar, onVoltar }) {
  const amostra = planilha.linhas.slice(0, 3);
  const exemplo = (cab) => amostra.map((l) => l[cab]).filter((v) => String(v ?? "").trim() !== "").slice(0, 2).join(" · ");
  const usado = (cab, campo) => CAMPOS.some((c) => c !== campo && colunas[c] === cab);

  return (
    <section className="panel etapa" aria-labelledby="t-colunas">
      <Passos atual={2} />
      <h2 id="t-colunas">Confira as colunas</h2>
      <p className="sub">
        Encontramos {planilha.linhas.length} produtos em <b>{planilha.nome}</b>. Veja se cada informação
        está na coluna certa. Se faltar alguma, tudo bem: a regra dela só não é aplicada.
      </p>
      <div className="campos">
        {CAMPOS.map((campo) => (
          <label key={campo} className={`campo ${colunas[campo] ? "" : "vazio"}`}>
            <span className="rotulo">{ROTULOS[campo][0]}</span>
            <select
              value={colunas[campo] ?? ""}
              onChange={(e) => setColunas({ ...colunas, [campo]: e.target.value || null })}
            >
              <option value="">{campo === "nome" ? "Escolha a coluna" : "Minha planilha não tem"}</option>
              {planilha.cabecalhos.map((cab) => (
                <option key={cab} value={cab} disabled={usado(cab, campo)}>{cab}</option>
              ))}
            </select>
            <span className="dica">{colunas[campo] ? exemplo(colunas[campo]) || "(vazia nas primeiras linhas)" : ROTULOS[campo][1]}</span>
          </label>
        ))}
      </div>

      <label className="check">
        <input type="checkbox" checked={farmacia} onChange={(e) => setFarmacia(e.target.checked)} />
        <span><b>Minha loja é farmácia ou drogaria.</b> Remédios continuam ativos, com um aviso para conferir.</span>
      </label>
      <details className="loja">
        <summary>Itens que a loja não quer vender pelo app (opcional)</summary>
        <label>
          Palavras separadas por vírgula
          <input type="text" value={remover} onChange={(e) => setRemover(e.target.value)} placeholder="ex.: COPÃO, PRODUTO DE BALCÃO" autoComplete="off" />
        </label>
      </details>

      <div className="actions fim">
        <button type="button" onClick={onVoltar}>Trocar planilha</button>
        <button type="button" className="primary" disabled={!colunas.nome} onClick={onLimpar}>Limpar planilha</button>
      </div>
    </section>
  );
}

const FILTROS = [
  ["conferir", "Precisam de conferência"],
  ["todos", "Catálogo"],
  ["inativos", "Inativos"],
  ["fora", "Fora do catálogo"],
];

function Resultado({ resultado, filtro, setFiltro, onBaixar, onColunas, onRecomecar }) {
  const { resumo, itens } = resultado;
  const lista = useMemo(() => itens.filter((i) => {
    if (filtro === "fora") return i.situacao === FORA;
    if (i.situacao === FORA) return false;
    if (filtro === "conferir") return i.conferir;
    if (filtro === "inativos") return i.situacao !== ATIVO;
    return true;
  }), [itens, filtro]);
  const contagem = {
    conferir: resumo["Precisam de conferência"],
    todos: resumo["Prontos para vender"] + resumo["Inativos"],
    inativos: resumo["Inativos"],
    fora: resumo["Fora do catálogo"],
  };

  return (
    <section aria-labelledby="t-resultado" className="etapa-resultado">
      <div className="panel etapa">
        <Passos atual={3} />
        <h2 id="t-resultado">Planilha pronta</h2>
        <div className="stats">
          <Stat n={resumo["Prontos para vender"]} rotulo="prontos para vender" tom="ok" />
          <Stat n={resumo["Inativos"]} rotulo="inativos" />
          <Stat n={resumo["Precisam de conferência"]} rotulo="pedem sua conferência" tom="warn" />
          <Stat n={resumo["Fora do catálogo"]} rotulo="fora do catálogo" tom="del" />
        </div>
        <div className="actions inicio">
          <button type="button" className="primary" onClick={onBaixar}>Baixar planilha</button>
          <button type="button" onClick={onColunas}>Ajustar colunas</button>
          <button type="button" onClick={onRecomecar}>Outra planilha</button>
        </div>
        <p className="privacy">A planilha baixada tem as suas colunas originais e mais três: o que fizemos, atenção e conferir.</p>
      </div>

      <div className="tabs" role="tablist" aria-label="Filtrar produtos">
        {FILTROS.map(([id, rotulo]) => (
          <button key={id} role="tab" aria-selected={filtro === id} onClick={() => setFiltro(id)}>
            {rotulo} <span className="conta">{contagem[id]}</span>
          </button>
        ))}
      </div>

      {lista.length === 0 ? (
        <p className="panel vazio-lista">Nenhum produto aqui.</p>
      ) : (
        <ul className="itens">
          {lista.slice(0, LIMITE).map((item, i) => <Item key={i} item={item} />)}
        </ul>
      )}
      {lista.length > LIMITE && (
        <p className="sub">Mostrando {LIMITE} de {lista.length}. A planilha baixada tem todos.</p>
      )}
    </section>
  );
}

function Stat({ n, rotulo, tom = "" }) {
  return <div className={`stat ${tom}`}><b>{n}</b><span>{rotulo}</span></div>;
}

function Item({ item }) {
  const tag = item.situacao === FORA ? ["Fora", "t-removido"]
    : item.situacao === ATIVO ? ["Ativo", "t-ativo"] : ["Inativo", "t-inativo"];
  return (
    <li className={`panel item ${item.conferir && item.situacao !== FORA ? "conferir" : ""}`}>
      <div className="item-topo">
        <span className="item-nome">{String(item.nome ?? "").trim() || "(sem nome)"}</span>
        <span className={`tag ${tag[1]}`}>{tag[0]}</span>
        {item.conferir && item.situacao !== FORA && <span className="tag t-conferir">Conferir</span>}
      </div>
      <p className="item-feito">{item.explicacao}</p>
      {item.avisos.length > 0 && (
        <ul className="item-avisos">{item.avisos.map((a) => <li key={a}>{a}</li>)}</ul>
      )}
    </li>
  );
}
