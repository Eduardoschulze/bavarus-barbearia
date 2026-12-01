// ==========================================================
// BAVARUS BARBEIROS
// SISTEMA DE AGENDAMENTO
// ==========================================================

const API = "/api";

// Mesmos limites usados no servidor (config.py). O servidor valida de novo:
// a validação aqui é só para avisar o cliente mais rápido.
const DIAS_MAXIMOS_ANTECEDENCIA = 30;   // RN02
const MAXIMO_SERVICOS = 4;              // RN08

// RF14 - valor enviado ao servidor quando o cliente não escolhe barbeiro
const SEM_PREFERENCIA = "qualquer";

// Barbeiros carregados da API, para achar a foto pelo id
let barbeirosCarregados = [];

// ==========================================================
// ESTADO DO AGENDAMENTO
// ==========================================================

const estado = {
    diaDisponivel: false,  // RN37 - o dia escolhido tem horários livres?
    barbeiro: null,
    servicos: [],
    data: "",
    horario: null,
    duracaoTotal: 0,
    valorTotal: 0,
    formaPagamento: null   // RF18 - { codigo, nome }
};

// ==========================================================
// ELEMENTOS DA PÁGINA
// ==========================================================

const listaBarbeiros =
    document.getElementById("lista-barbeiros");

const secaoServicos =
    document.getElementById("secao-servicos");

const listaServicos =
    document.getElementById("lista-servicos");

const secaoData =
    document.getElementById("secao-data");

const dataAgendamento =
    document.getElementById("data-agendamento");

const secaoHorarios =
    document.getElementById("secao-horarios");

const listaHorarios =
    document.getElementById("lista-horarios");

const secaoCliente =
    document.getElementById("secao-cliente");

const nomeCliente =
    document.getElementById("nome-cliente");

const telefoneCliente =
    document.getElementById("telefone-cliente");

const resumoAgendamento =
    document.getElementById("resumo-agendamento");

const resumoBarbeiro =
    document.getElementById("resumo-barbeiro");

const resumoServicos =
    document.getElementById("resumo-servicos");

const resumoData =
    document.getElementById("resumo-data");

const resumoHorario =
    document.getElementById("resumo-horario");

const resumoDuracao =
    document.getElementById("resumo-duracao");

const resumoTotal =
    document.getElementById("resumo-total");

const resumoPagamento =
    document.getElementById("resumo-pagamento");

const opcoesPagamento =
    document.querySelectorAll('input[name="forma-pagamento"]');

const confirmacaoPagamento =
    document.getElementById("confirmacao-pagamento");

const mensagemErro =
    document.getElementById("mensagem-erro");

const mensagemSucesso =
    document.getElementById("mensagem-sucesso");

const btnConfirmar =
    document.getElementById("btn-confirmar");

const agendamentoContainer =
    document.querySelector(".agendamento");

const confirmacaoFinal =
    document.getElementById("confirmacao-final");

// Entrada (T01): boas-vindas, escolha do barbeiro e faixa do escolhido
const entrada =
    document.getElementById("entrada");

const entradaInicio =
    document.getElementById("entrada-inicio");

const painelBarbeiros =
    document.getElementById("painel-barbeiros");

const entradaEscolhido =
    document.getElementById("entrada-escolhido");

const tituloEscolhaBarbeiro =
    document.getElementById("titulo-escolha-barbeiro");

const textoEscolha =
    document.getElementById("texto-escolha");

const btnContinuar =
    document.getElementById("btn-continuar");

const escolhidoFoto =
    document.getElementById("escolhido-foto");

const escolhidoRotulo =
    document.getElementById("escolhido-rotulo");

const escolhidoNome =
    document.getElementById("escolhido-nome");

const btnTrocarBarbeiro =
    document.getElementById("btn-trocar-barbeiro");

const confirmacaoBarbeiro =
    document.getElementById("confirmacao-barbeiro");

const confirmacaoData =
    document.getElementById("confirmacao-data");

const confirmacaoHorario =
    document.getElementById("confirmacao-horario");

const confirmacaoServicos =
    document.getElementById("confirmacao-servicos");

const confirmacaoTotal =
    document.getElementById("confirmacao-total");


// ==========================================================
// INICIALIZAÇÃO
// ==========================================================

document.addEventListener(
    "DOMContentLoaded",
    iniciar
);

async function iniciar() {


    definirDataMinima();

    esconderSecao(
        secaoServicos
    );

    esconderSecao(
        secaoData
    );

    esconderSecao(
        secaoHorarios
    );

    esconderSecao(
        secaoCliente
    );

    esconderSecao(
        resumoAgendamento
    );

    esconderSecao(
        agendamentoContainer
    );

    configurarEntrada();

    carregarFuncionamento();

    await carregarBarbeiros();

    await carregarServicos();

    configurarEventos();
}


// ==========================================================
// DIAS DE FUNCIONAMENTO (RN37) - texto embaixo do campo de data
// ==========================================================

async function carregarFuncionamento() {
    const dica = document.getElementById("dica-data");
    if (!dica || !dataAgendamento) return;
    const ate = dataAgendamento.max ? formatarDataCurta(dataAgendamento.max) : "";
    try {
        const resposta = await fetch(`${API}/funcionamento`);
        const dados = await resposta.json();
        if (resposta.ok && dados.texto) {
            dica.textContent =
                `Atendemos de ${dados.texto}. Escolha um dia de hoje até ${ate}.`;
            return;
        }
    } catch (erro) {
        console.error(erro);
    }
    dica.textContent = `Escolha um dia de hoje até ${ate}.`;
}

function formatarDataCurta(iso) {
    const [, mes, dia] = iso.split("-");
    return `${dia}/${mes}`;
}

// Mostra o aviso do dia (fechado / sem horários) e esconde o resto
function mostrarAvisoData(texto) {
    const aviso = document.getElementById("aviso-data");
    if (!aviso) return;
    aviso.textContent = texto || "";
    aviso.hidden = !texto;
}

function diaIndisponivel(texto) {
    estado.diaDisponivel = false;
    estado.horario = null;
    if (listaHorarios) listaHorarios.innerHTML = "";
    mostrarAvisoData(texto);
    esconderSecao(secaoHorarios);
    esconderSecao(secaoCliente);
    esconderSecao(resumoAgendamento);
    atualizarEstadoBotao();
}


// ==========================================================
// DATA MÍNIMA
// ==========================================================

function definirDataMinima() {

    if (!dataAgendamento) {
        return;
    }

    const hoje =
        new Date();

    const ano =
        hoje.getFullYear();

    const mes =
        String(
            hoje.getMonth() + 1
        ).padStart(2, "0");

    const dia =
        String(
            hoje.getDate()
        ).padStart(2, "0");

    dataAgendamento.min =
        `${ano}-${mes}-${dia}`;

    // RN02 - limite de dias de antecedência
    const limite =
        new Date(hoje);

    limite.setDate(
        limite.getDate() + DIAS_MAXIMOS_ANTECEDENCIA
    );

    dataAgendamento.max = [
        limite.getFullYear(),
        String(limite.getMonth() + 1).padStart(2, "0"),
        String(limite.getDate()).padStart(2, "0")
    ].join("-");
}


// ==========================================================
// ENTRADA (T01) - botão verde e painel de barbeiros
// ==========================================================

// Mostra só uma das partes da entrada:
// "inicio" (boas-vindas), "barbeiros" (escolha) ou "escolhido" (faixa no topo)
function mostrarEtapaEntrada(etapa) {

    entradaInicio.hidden = etapa !== "inicio";
    painelBarbeiros.hidden = etapa !== "barbeiros";
    entradaEscolhido.hidden = etapa !== "escolhido";

    entrada.classList.toggle(
        "compacta",
        etapa === "escolhido"
    );
}


function configurarEntrada() {

    document
        .getElementById("btn-agendar-agora")
        .addEventListener("click", abrirEscolhaBarbeiro);

    document
        .getElementById("btn-voltar-inicio")
        .addEventListener("click", function () {
            mostrarEtapaEntrada("inicio");
        });

    btnContinuar.addEventListener("click", continuarComBarbeiro);

    btnTrocarBarbeiro.addEventListener("click", abrirEscolhaBarbeiro);
}


function abrirEscolhaBarbeiro() {

    mostrarEtapaEntrada("barbeiros");

    window.scrollTo({ top: 0, behavior: "smooth" });

    // Leva o foco (e o leitor de tela) para o título do painel
    tituloEscolhaBarbeiro.focus({ preventScroll: true });
}


// Depois de escolher: a entrada vira uma faixa e as próximas etapas aparecem
function continuarComBarbeiro() {

    if (!estado.barbeiro) {
        return;
    }

    if (confirmacaoFinal) {
        confirmacaoFinal.hidden = true;
        confirmacaoFinal.style.display = "none";
    }

    preencherFoto(escolhidoFoto, estado.barbeiro);
    escolhidoRotulo.textContent = "Seu barbeiro";
    escolhidoNome.textContent = estado.barbeiro.nome;
    btnTrocarBarbeiro.textContent = "Trocar barbeiro";

    mostrarEtapaEntrada("escolhido");

    mostrarSecao(agendamentoContainer);
    mostrarSecao(secaoServicos);

    if (
        estado.servicos.length > 0 &&
        estado.data
    ) {
        carregarDisponibilidade();
    }

    atualizarResumo();
    limparMensagem();

    secaoServicos.scrollIntoView({ behavior: "smooth", block: "start" });
}


// ==========================================================
// CARREGAR BARBEIROS
// ==========================================================

async function carregarBarbeiros() {

    try {

        const resposta =
            await fetch(
                `${API}/barbeiros`
            );

        if (!resposta.ok) {

            throw new Error(
                "Erro ao carregar barbeiros."
            );
        }

        const barbeiros =
            await resposta.json();

        barbeirosCarregados = barbeiros;

        listaBarbeiros.replaceChildren();

        barbeiros.forEach(barbeiro => {
            listaBarbeiros.appendChild(
                criarCartaoBarbeiro(barbeiro, "Barbeiro")
            );
        });

        // RF14 - "Sem preferência": o servidor escolhe quem está livre (RN23)
        if (barbeiros.length > 1) {
            listaBarbeiros.appendChild(
                criarCartaoBarbeiro(
                    { id: SEM_PREFERENCIA, nome: "Sem preferência", foto_url: null },
                    "Primeiro horário livre"
                )
            );
        }

        if (barbeiros.length === 0) {
            listaBarbeiros.innerHTML = `
                <div class="carregando">
                    Nenhum barbeiro disponível no momento.
                </div>
            `;
        }

    } catch (erro) {

        listaBarbeiros.innerHTML = `
            <div class="carregando">
                Não foi possível carregar os barbeiros. Atualize a página.
            </div>
        `;
    }
}


// Cartão clicável com a foto (ou iniciais), o nome e o papel
function criarCartaoBarbeiro(barbeiro, papel) {

    const cartao =
        document.createElement("button");

    cartao.type = "button";
    cartao.className = "cartao-barbeiro";
    cartao.dataset.id = barbeiro.id;
    cartao.setAttribute("aria-pressed", "false");

    const check =
        document.createElement("span");

    check.className = "cartao-check";
    check.setAttribute("aria-hidden", "true");
    check.innerHTML =
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"></path></svg>';

    const foto =
        document.createElement("span");

    foto.setAttribute("aria-hidden", "true");
    preencherFoto(foto, barbeiro);

    const textos =
        document.createElement("span");

    const nome =
        document.createElement("span");

    nome.className = "cartao-nome";
    nome.textContent = barbeiro.nome;

    const descricao =
        document.createElement("span");

    descricao.className = "cartao-papel";
    descricao.textContent = papel;

    textos.append(nome, descricao);
    cartao.append(check, foto, textos);

    cartao.addEventListener("click", function () {
        selecionarBarbeiro(barbeiro, cartao);
    });

    return cartao;
}


// Coloca na "bolinha" a foto do barbeiro, as iniciais ou o ícone de tesoura
function preencherFoto(elemento, barbeiro) {

    elemento.replaceChildren();
    elemento.className = "foto-barbeiro";

    if (barbeiro.id === SEM_PREFERENCIA) {
        elemento.classList.add("qualquer");
        elemento.innerHTML =
            '<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="3"></circle><circle cx="6" cy="18" r="3"></circle><path d="M20 4 8.12 15.88"></path><path d="M14.47 14.48 20 20"></path><path d="M8.12 8.12 12 12"></path></svg>';
        return;
    }

    if (barbeiro.foto_url) {
        const imagem =
            document.createElement("img");

        imagem.src = barbeiro.foto_url;
        imagem.alt = "";
        imagem.loading = "lazy";

        // Se a foto não abrir, volta para as iniciais
        imagem.addEventListener("error", function () {
            elemento.textContent = obterIniciais(barbeiro.nome);
        });

        elemento.appendChild(imagem);
        return;
    }

    elemento.textContent =
        obterIniciais(barbeiro.nome);
}


// ==========================================================
// SELECIONAR BARBEIRO
// ==========================================================

function selecionarBarbeiro(
    barbeiro,
    cartao
) {

    estado.barbeiro =
        barbeiro;

    estado.horario =
        null;

    document
        .querySelectorAll(".cartao-barbeiro")
        .forEach(elemento => {
            elemento.setAttribute("aria-pressed", "false");
        });

    cartao.setAttribute("aria-pressed", "true");

    textoEscolha.replaceChildren(
        "Você escolheu ",
        Object.assign(
            document.createElement("strong"),
            { textContent: barbeiro.nome }
        )
    );

    btnContinuar.disabled = false;

    limparMensagem();
}


// ==========================================================
// CARREGAR SERVIÇOS
// ==========================================================

async function carregarServicos() {

    try {

        const resposta =
            await fetch(
                `${API}/servicos`
            );

        if (!resposta.ok) {

            throw new Error(
                "Erro ao carregar serviços."
            );
        }

        const servicos =
            await resposta.json();

        listaServicos.innerHTML =
            "";

        servicos.forEach(
            servico => {

                const card =
                    document.createElement(
                        "div"
                    );

                card.className =
                    "card-servico";

                card.dataset.id =
                    servico.id;

                const preco =
                    Number(
                        servico.preco_centavos
                    ) / 100;

                card.innerHTML = `
                    <div>
                        <h3>
                            ${escaparHTML(
                                servico.nome
                            )}
                        </h3>

                        <p>
                            ${servico.duracao_minutos}
                            minutos
                        </p>
                    </div>

                    <strong>
                        ${formatarMoeda(
                            preco
                        )}
                    </strong>
                `;

                card.addEventListener(
                    "click",
                    function () {

                        selecionarServico(
                            servico,
                            card
                        );

                    }
                );

                listaServicos.appendChild(
                    card
                );
            }
        );


    } catch (erro) {

        console.error(
            erro
        );

        mostrarErro(
            "Não foi possível carregar os serviços."
        );
    }
}


// ==========================================================
// SELECIONAR SERVIÇO
// ==========================================================

function selecionarServico(
    servico,
    card
) {


    const indice =
        estado.servicos.findIndex(
            item =>
                item.id === servico.id
        );

    if (indice !== -1) {

        estado.servicos.splice(
            indice,
            1
        );

        card.classList.remove(
            "selecionado"
        );

    } else {

        // RN08 - limite de serviços por agendamento
        if (
            estado.servicos.length >= MAXIMO_SERVICOS
        ) {

            mostrarErro(
                `Selecione no máximo ${MAXIMO_SERVICOS} serviços por agendamento.`
            );

            return;
        }

        estado.servicos.push(
            servico
        );

        card.classList.add(
            "selecionado"
        );
    }

    calcularTotais();

    if (
        estado.servicos.length > 0
    ) {

        mostrarSecao(
            secaoData
        );

    } else {

        esconderSecao(
            secaoData
        );

        esconderSecao(
            secaoHorarios
        );

        esconderSecao(
            secaoCliente
        );

        estado.horario =
            null;
    }

    if (
        estado.barbeiro &&
        estado.servicos.length > 0 &&
        estado.data
    ) {

        carregarDisponibilidade();

    } else {

        esconderSecao(
            secaoHorarios
        );
    }

    atualizarResumo();

    limparMensagem();
}


// ==========================================================
// CALCULAR TOTAIS
// ==========================================================

function calcularTotais() {

    estado.duracaoTotal =
        estado.servicos.reduce(
            (
                total,
                servico
            ) => {

                return (
                    total +
                    Number(
                        servico.duracao_minutos
                    )
                );

            },
            0
        );

    const totalCentavos =
        estado.servicos.reduce(
            (
                total,
                servico
            ) => {

                return (
                    total +
                    Number(
                        servico.preco_centavos
                    )
                );

            },
            0
        );

    estado.valorTotal =
        totalCentavos / 100;
}


// ==========================================================
// EVENTOS
// ==========================================================

function configurarEventos() {

    // ------------------------------------------------------
    // DATA
    // ------------------------------------------------------

    if (dataAgendamento) {

        dataAgendamento.addEventListener(
            "change",
            function () {

                estado.data =
                    dataAgendamento.value;

                estado.horario =
                    null;

                estado.diaDisponivel = false;
                mostrarAvisoData("");

                limparMensagem();

                if (
                    estado.barbeiro &&
                    estado.servicos.length > 0 &&
                    estado.data
                ) {

                    carregarDisponibilidade();

                } else {

                    esconderSecao(
                        secaoHorarios
                    );

                    esconderSecao(
                        secaoCliente
                    );
                }

                atualizarResumo();
            }
        );
    }


    // ------------------------------------------------------
    // NOME
    // ------------------------------------------------------

    if (nomeCliente) {

        nomeCliente.addEventListener(
            "input",
            function () {

                atualizarResumo();
            }
        );
    }


    // ------------------------------------------------------
    // TELEFONE
    // ------------------------------------------------------

    if (telefoneCliente) {

        telefoneCliente.addEventListener(
            "input",
            function (evento) {

                aplicarMascaraTelefone(
                    evento
                );

                atualizarResumo();
            }
        );
    }


    // ------------------------------------------------------
    // FORMA DE PAGAMENTO (RF18)
    // ------------------------------------------------------

    opcoesPagamento.forEach(opcao => {
        opcao.addEventListener("change", function () {
            estado.formaPagamento = {
                codigo: opcao.value,
                nome: opcao.nextElementSibling.textContent.trim()
            };
            atualizarResumo();
        });
    });


    // ------------------------------------------------------
    // BOTÃO CONFIRMAR
    // ------------------------------------------------------

    if (btnConfirmar) {

        btnConfirmar.addEventListener(
            "click",
            confirmarAgendamento
        );
    }

}


// ==========================================================
// BUSCAR DISPONIBILIDADE
// ==========================================================

async function carregarDisponibilidade() {

    if (
        !estado.barbeiro ||
        estado.servicos.length === 0 ||
        !estado.data
    ) {

        return;
    }

    try {

        mostrarCarregandoHorarios();

        const idsServicos =
            estado.servicos
                .map(
                    servico =>
                        servico.id
                )
                .join(",");

        const parametros =
            new URLSearchParams({

                barbeiro_id:
                    estado.barbeiro.id,

                data:
                    estado.data,

                servico_ids:
                    idsServicos
            });

        const resposta =
            await fetch(
                `${API}/disponibilidade?${parametros.toString()}`
            );

        const dados =
            await resposta.json();

        if (!resposta.ok) {

            throw new Error(
                dados.erro ||
                "Erro ao consultar horários."
            );
        }

        estado.duracaoTotal =
            dados.duracao_total_minutos;

        // RN37 - fechado neste dia, ou sem nenhum horário livre:
        // só o aviso aparece (sem horários, dados e resumo).
        if (
            dados.aberto === false ||
            !Array.isArray(dados.horarios) ||
            dados.horarios.length === 0
        ) {
            diaIndisponivel(
                dados.aviso ||
                "Não há horários livres nesta data. Escolha outro dia."
            );
            return;
        }

        estado.diaDisponivel = true;
        mostrarAvisoData("");

        renderizarHorarios(
            dados.horarios
        );

    } catch (erro) {

        console.error(
            erro
        );

        esconderSecao(
            secaoHorarios
        );

        mostrarErro(
            erro.message ||
            "Não foi possível consultar os horários."
        );
    }
}


// ==========================================================
// MOSTRAR HORÁRIOS
// ==========================================================

function renderizarHorarios(
    horarios
) {

    if (!listaHorarios) {
        return;
    }

    // Limpa a lista anterior
    listaHorarios.innerHTML =
        "";

    /*
     * IMPORTANTE:
     * Não apagamos o horário recebido da API.
     *
     * O backend já envia somente os horários
     * realmente disponíveis.
     */

    if (
        !Array.isArray(horarios) ||
        horarios.length === 0
    ) {

        estado.horario =
            null;

        listaHorarios.innerHTML = `
            <div class="sem-horarios">
                <p>
                    Não há horários disponíveis
                    para esta data.
                </p>
            </div>
        `;

        mostrarSecao(
            secaoHorarios
        );

        esconderSecao(
            secaoCliente
        );

        atualizarResumo();

        return;
    }

    /*
     * Ordenamos apenas para garantir a sequência
     * cronológica.
     *
     * O horário 09:00, por exemplo, permanece
     * na lista se vier da API.
     */

    const horariosOrdenados =
        [...horarios].sort(
            (a, b) => {

                return (
                    converterMinutos(
                        a.inicio
                    ) -
                    converterMinutos(
                        b.inicio
                    )
                );

            }
        );

    const fragmento =
        document.createDocumentFragment();

    horariosOrdenados.forEach(
        horario => {

            if (
                !horario ||
                !horario.inicio ||
                !horario.fim
            ) {

                return;
            }

            const botao =
                document.createElement(
                    "button"
                );

            botao.type =
                "button";

            botao.className =
                "horario";

            botao.innerHTML = `
                <strong>
                    ${escaparHTML(
                        horario.inicio
                    )}
                </strong>

                <span>
                    até
                    ${escaparHTML(
                        horario.fim
                    )}
                </span>
            `;

            botao.addEventListener(
                "click",
                function () {

                    selecionarHorario(
                        horario,
                        botao
                    );

                }
            );

            fragmento.appendChild(
                botao
            );
        }
    );

    listaHorarios.appendChild(
        fragmento
    );

    mostrarSecao(
        secaoHorarios
    );

    atualizarResumo();
}


// ==========================================================
// CONVERTER HORÁRIO PARA MINUTOS
// ==========================================================

function converterMinutos(
    horario
) {

    if (
        typeof horario !==
        "string"
    ) {

        return 0;
    }

    const partes =
        horario.split(":");

    const horas =
        Number(
            partes[0]
        );

    const minutos =
        Number(
            partes[1]
        );

    if (
        Number.isNaN(horas) ||
        Number.isNaN(minutos)
    ) {

        return 0;
    }

    return (
        horas * 60 +
        minutos
    );
}


// ==========================================================
// SELECIONAR HORÁRIO
// ==========================================================

function selecionarHorario(
    horario,
    botao
) {

    estado.horario =
        horario;

    document
        .querySelectorAll(
            ".horario"
        )
        .forEach(
            elemento => {

                elemento.classList.remove(
                    "selecionado"
                );

            }
        );

    botao.classList.add(
        "selecionado"
    );

    mostrarSecao(
        secaoCliente
    );

    atualizarResumo();

    limparMensagem();
}


// ==========================================================
// CONFIRMAR AGENDAMENTO
// ==========================================================

async function confirmarAgendamento() {

    limparMensagem();

    const nome =
        nomeCliente.value.trim();

    const telefone =
        telefoneCliente.value
            .replace(
                /\D/g,
                ""
            );


    // ------------------------------------------------------
    // VALIDAÇÕES
    // ------------------------------------------------------

    if (!estado.barbeiro) {

        mostrarErro(
            "Selecione um barbeiro."
        );

        return;
    }

    if (
        estado.servicos.length === 0
    ) {

        mostrarErro(
            "Selecione pelo menos um serviço."
        );

        return;
    }

    if (!estado.data) {

        mostrarErro(
            "Escolha uma data."
        );

        return;
    }

    if (!estado.horario) {

        mostrarErro(
            "Escolha um horário."
        );

        return;
    }

    const erroNome =
        validarNome(nome);

    if (erroNome) {

        mostrarErro(
            erroNome
        );

        nomeCliente.focus();

        return;
    }

    const erroTelefone =
        validarTelefone(telefone);

    if (erroTelefone) {

        mostrarErro(
            erroTelefone
        );

        telefoneCliente.focus();

        return;
    }


    if (!estado.formaPagamento) {

        mostrarErro(
            "Escolha a forma de pagamento."
        );

        opcoesPagamento[0]?.focus();

        return;
    }


    // ------------------------------------------------------
    // DESABILITA BOTÃO
    // ------------------------------------------------------

    btnConfirmar.disabled =
        true;

    btnConfirmar.textContent =
        "Agendando...";


    try {

        const dados = {

            cliente: {

                nome:
                    nome,

                telefone:
                    telefone
            },

            barbeiro_id:
                estado.barbeiro.id,

            data:
                estado.data,

            horario:
                estado.horario.inicio,

            servico_ids:
                estado.servicos.map(
                    servico =>
                        servico.id
                ),

            forma_pagamento:
                estado.formaPagamento.codigo
        };


        const resposta =
            await fetch(
                `${API}/agendamentos`,
                {
                    method:
                        "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body:
                        JSON.stringify(
                            dados
                        )
                }
            );


        const resultado =
            await resposta.json()
                .catch(() => ({}));


        // --------------------------------------------------
        // HORÁRIO OCUPADO
        // --------------------------------------------------

        if (
            resposta.status === 409
        ) {

            mostrarErro(
                resultado.erro ||
                "Esse horário já foi ocupado."
            );

            await carregarDisponibilidade();

            return;
        }


        // --------------------------------------------------
        // OUTRO ERRO
        // --------------------------------------------------

        if (
            !resposta.ok
        ) {

            throw new Error(
                resultado.erro ||
                "Não foi possível realizar o agendamento."
            );
        }


        // --------------------------------------------------
        // SUCESSO
        // --------------------------------------------------

        mostrarConfirmacaoFinal(
            resultado.agendamento || {}
        );

    } catch (erro) {

        console.error(
            erro
        );

        mostrarErro(
            erro.message ||
            "Erro ao realizar agendamento."
        );

    } finally {

        btnConfirmar.disabled =
            false;

        btnConfirmar.textContent =
            "Confirmar agendamento";

        atualizarEstadoBotao();
    }
}


function mostrarConfirmacaoFinal(agendamento) {
    if (!confirmacaoFinal || !agendamentoContainer) {
        mostrarSucesso("Agendamento realizado! O barbeiro vai confirmar pelo WhatsApp.");
        return;
    }

    confirmacaoBarbeiro.textContent =
        agendamento.barbeiro?.nome || estado.barbeiro?.nome || "-";

    confirmacaoData.textContent =
        formatarData(agendamento.data || estado.data);

    confirmacaoHorario.textContent =
        `${agendamento.inicio || estado.horario?.inicio || "-"} às ${agendamento.fim || estado.horario?.fim || "-"}`;

    confirmacaoServicos.textContent =
        (agendamento.servicos || estado.servicos.map(servico => servico.nome))
            .join(", ") || "-";

    if (confirmacaoPagamento) {
        confirmacaoPagamento.textContent =
            agendamento.forma_pagamento_nome || estado.formaPagamento?.nome || "-";
    }

    confirmacaoTotal.textContent =
        formatarMoeda(
            Number(agendamento.valor_total ?? estado.valorTotal)
        );

    mostrarCodigoECancelamento(agendamento);

    limparMensagem();
    reiniciarFormularioAgendamento();

    // A faixa do topo passa a oferecer um novo agendamento
    // Com "Sem preferência" quem atende só é conhecido agora (RN23)
    const atendente =
        barbeirosCarregados.find(b => b.id === agendamento.barbeiro?.id) ||
        agendamento.barbeiro ||
        { nome: "BAVARUS" };

    preencherFoto(escolhidoFoto, atendente);
    escolhidoRotulo.textContent = "Agendamento realizado";
    escolhidoNome.textContent =
        agendamento.barbeiro?.nome
            ? `Com ${agendamento.barbeiro.nome}`
            : "Horário reservado";
    btnTrocarBarbeiro.textContent = "Agendar outro horário";
    mostrarEtapaEntrada("escolhido");

    confirmacaoFinal.hidden = false;
    confirmacaoFinal.style.display = "";
    window.scrollTo({ top: 0, behavior: "smooth" });
}


// ==========================================================
// CÓDIGO E LINK DE CANCELAMENTO (RF21, RN39, RN40)
// O celular guarda o link; o cliente guarda o código.
// ==========================================================

function mostrarCodigoECancelamento(agendamento) {
    const blocoCodigo = document.getElementById("bloco-codigo");
    const acoes = document.getElementById("confirmacao-acoes");

    if (!agendamento.token || !agendamento.codigo) {
        blocoCodigo.hidden = true;
        acoes.hidden = true;
        return;
    }

    // Mesmo celular: "Meus agendamentos" já mostra este horário
    if (window.BavarusMeus) {
        window.BavarusMeus.guardar(agendamento.token);
    }

    const horas = agendamento.cancelamento_antecedencia_horas || 2;
    document.getElementById("confirmacao-codigo").textContent = agendamento.codigo;
    document.getElementById("codigo-prazo").textContent =
        `Dá para cancelar até ${horas} hora${horas === 1 ? "" : "s"} antes.`;
    blocoCodigo.hidden = false;

    const botaoCopiar = document.getElementById("btn-copiar-codigo");
    botaoCopiar.textContent = "Copiar código";
    botaoCopiar.onclick = async function () {
        try {
            await navigator.clipboard.writeText(agendamento.codigo);
            botaoCopiar.textContent = "Código copiado ✓";
        } catch (erro) {
            botaoCopiar.textContent = `Anote: ${agendamento.codigo}`;
        }
    };

    const servicos = (agendamento.servicos || []).join(", ");
    const barbeiro = agendamento.barbeiro?.nome || "BAVARUS";
    const dataBR = formatarData(agendamento.data);
    const resumo =
        `Meu horário na BAVARUS Barbeiros\n` +
        `📅 ${dataBR} às ${agendamento.inicio}\n` +
        `✂️ ${servicos}\n` +
        `💈 Barbeiro: ${barbeiro}\n\n` +
        `Para cancelar (até ${horas}h antes): ${agendamento.link_cancelamento}\n` +
        `Código: ${agendamento.codigo}`;

    // "Mandar pro meu WhatsApp": abre a conversa com o próprio número
    // (no WhatsApp ela aparece como "Você"), com tudo escrito.
    const telefone = agendamento.cliente?.telefone;
    const meuWhats = document.getElementById("btn-meu-whatsapp");
    meuWhats.hidden = !telefone;
    if (telefone) {
        meuWhats.href = `https://wa.me/55${telefone}?text=${encodeURIComponent(resumo)}`;
    }

    // "Adicionar à minha agenda": evento com lembrete e o link no texto
    const inicio = `${agendamento.data.replaceAll("-", "")}T${agendamento.inicio.replace(":", "")}00`;
    const fim = `${agendamento.data.replaceAll("-", "")}T${agendamento.fim.replace(":", "")}00`;
    const titulo = `${servicos} na BAVARUS`;
    const botaoAgenda = document.getElementById("btn-adicionar-agenda");
    const ehIphone = /iPhone|iPad|iPod/i.test(navigator.userAgent);

    if (ehIphone) {
        // iPhone: arquivo .ics, que o Calendário abre direto
        const ics = [
            "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//BAVARUS//Agendamento//PT",
            "BEGIN:VEVENT",
            `UID:${agendamento.token}@bavarus`,
            `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, "").slice(0, 15)}Z`,
            `DTSTART;TZID=America/Sao_Paulo:${inicio}`,
            `DTEND;TZID=America/Sao_Paulo:${fim}`,
            `SUMMARY:${titulo}`,
            `DESCRIPTION:${resumo.replace(/\n/g, "\\n")}`,
            "BEGIN:VALARM", "TRIGGER:-PT3H", "ACTION:DISPLAY", `DESCRIPTION:${titulo}`, "END:VALARM",
            "END:VEVENT", "END:VCALENDAR",
        ].join("\r\n");
        botaoAgenda.href = `data:text/calendar;charset=utf-8,${encodeURIComponent(ics)}`;
        botaoAgenda.removeAttribute("target");
        botaoAgenda.setAttribute("download", "horario-bavarus.ics");
    } else {
        botaoAgenda.href =
            "https://calendar.google.com/calendar/render?action=TEMPLATE" +
            `&text=${encodeURIComponent(titulo)}` +
            `&dates=${inicio}/${fim}` +
            "&ctz=America/Sao_Paulo" +
            `&details=${encodeURIComponent(resumo)}`;
        botaoAgenda.target = "_blank";
        botaoAgenda.removeAttribute("download");
    }

    acoes.hidden = false;
}


function reiniciarFormularioAgendamento() {
    estado.barbeiro = null;
    estado.servicos = [];
    estado.data = "";
    estado.horario = null;
    estado.duracaoTotal = 0;
    estado.valorTotal = 0;
    estado.formaPagamento = null;
    estado.diaDisponivel = false;
    mostrarAvisoData("");
    opcoesPagamento.forEach(opcao => { opcao.checked = false; });

    if (nomeCliente) nomeCliente.value = "";
    if (telefoneCliente) telefoneCliente.value = "";
    if (dataAgendamento) dataAgendamento.value = "";

    document
        .querySelectorAll(".card-servico, .horario")
        .forEach(elemento => elemento.classList.remove("selecionado"));

    document
        .querySelectorAll(".cartao-barbeiro")
        .forEach(elemento => elemento.setAttribute("aria-pressed", "false"));

    textoEscolha.textContent = "Nenhum barbeiro escolhido ainda.";
    btnContinuar.disabled = true;

    esconderSecao(secaoServicos);
    esconderSecao(secaoData);
    esconderSecao(secaoHorarios);
    esconderSecao(secaoCliente);
    esconderSecao(resumoAgendamento);

    if (listaHorarios) {
        listaHorarios.innerHTML = `
            <div class="mensagem-inicial">
                Selecione uma data para consultar os horários disponíveis.
            </div>
        `;
    }

    limparMensagem();
    if (btnConfirmar) {
        btnConfirmar.disabled = true;
        btnConfirmar.textContent = "Confirmar agendamento";
    }

    esconderSecao(agendamentoContainer);
    atualizarResumo();
}


// ==========================================================
// ATUALIZAR RESUMO
// ==========================================================

function atualizarResumo() {

    if (!resumoAgendamento) {
        return;
    }


    // ------------------------------------------------------
    // BARBEIRO
    // ------------------------------------------------------

    if (resumoBarbeiro) {

        resumoBarbeiro.textContent =
            estado.barbeiro
                ? estado.barbeiro.nome
                : "-";
    }


    // ------------------------------------------------------
    // SERVIÇOS
    // ------------------------------------------------------

    if (resumoServicos) {

        if (
            estado.servicos.length === 0
        ) {

            resumoServicos.textContent =
                "-";

        } else {

            resumoServicos.textContent =
                estado.servicos
                    .map(
                        servico =>
                            servico.nome
                    )
                    .join(", ");
        }
    }


    // ------------------------------------------------------
    // DATA
    // ------------------------------------------------------

    if (resumoData) {

        resumoData.textContent =
            estado.data
                ? formatarData(
                    estado.data
                )
                : "-";
    }


    // ------------------------------------------------------
    // HORÁRIO
    // ------------------------------------------------------

    if (resumoHorario) {

        resumoHorario.textContent =
            estado.horario
                ? `${estado.horario.inicio} às ${estado.horario.fim}`
                : "-";
    }


    // ------------------------------------------------------
    // DURAÇÃO
    // ------------------------------------------------------

    if (resumoPagamento) {
        resumoPagamento.textContent =
            estado.formaPagamento
                ? estado.formaPagamento.nome
                : "-";
    }


    if (resumoDuracao) {

        resumoDuracao.textContent =
            estado.duracaoTotal > 0
                ? formatarDuracao(
                    estado.duracaoTotal
                )
                : "-";
    }


    // ------------------------------------------------------
    // VALOR
    // ------------------------------------------------------

    if (resumoTotal) {

        resumoTotal.textContent =
            estado.valorTotal > 0
                ? formatarMoeda(
                    estado.valorTotal
                )
                : "R$ 0,00";
    }


    // ------------------------------------------------------
    // MOSTRAR RESUMO
    // ------------------------------------------------------

    if (
        estado.barbeiro &&
        estado.servicos.length > 0 &&
        estado.data &&
        estado.diaDisponivel
    ) {

        mostrarSecao(
            resumoAgendamento
        );

    } else {

        esconderSecao(
            resumoAgendamento
        );
    }


    atualizarEstadoBotao();
}


// ==========================================================
// ATUALIZAR BOTÃO
// ==========================================================

function atualizarEstadoBotao() {

    if (!btnConfirmar) {
        return;
    }

    const nome =
        nomeCliente
            ? nomeCliente.value.trim()
            : "";

    const telefone =
        telefoneCliente
            ? telefoneCliente.value.replace(
                /\D/g,
                ""
            )
            : "";

    const valido =
        estado.barbeiro &&
        estado.servicos.length > 0 &&
        estado.data &&
        estado.horario &&
        !validarNome(nome) &&
        !validarTelefone(telefone) &&
        estado.formaPagamento;

    btnConfirmar.disabled =
        !valido;
}


// ==========================================================
// MOSTRAR SEÇÃO
// ==========================================================

function mostrarSecao(
    elemento
) {

    if (!elemento) {
        return;
    }

    elemento.hidden =
        false;

    elemento.style.display =
        "block";

    /*
     * IMPORTANTE:
     * Quando uma etapa é liberada,
     * removemos a classe que bloqueia
     * os cliques.
     */

    elemento.classList.remove(
        "desabilitada"
    );
}


// ==========================================================
// ESCONDER SEÇÃO
// ==========================================================

function esconderSecao(
    elemento
) {

    if (!elemento) {
        return;
    }

    elemento.hidden =
        true;

    elemento.style.display =
        "none";

    elemento.classList.add(
        "desabilitada"
    );
}


// ==========================================================
// CARREGANDO HORÁRIOS
// ==========================================================

function mostrarCarregandoHorarios() {

    mostrarSecao(
        secaoHorarios
    );

    listaHorarios.innerHTML = `
        <div class="carregando">
            <p>
                Consultando horários disponíveis...
            </p>
        </div>
    `;
}


// ==========================================================
// MENSAGEM DE ERRO
// ==========================================================

function mostrarErro(
    mensagem
) {

    if (!mensagemErro) {
        return;
    }

    if (!mensagem) {

        mensagemErro.textContent =
            "";

        mensagemErro.style.display =
            "none";

        return;
    }

    mensagemErro.textContent =
        mensagem;

    mensagemErro.style.display =
        "block";

    if (mensagemSucesso) {

        mensagemSucesso.style.display =
            "none";
    }
}


// ==========================================================
// MENSAGEM DE SUCESSO
// ==========================================================

function mostrarSucesso(
    mensagem
) {

    if (!mensagemSucesso) {
        return;
    }

    mensagemSucesso.textContent =
        mensagem;

    mensagemSucesso.style.display =
        "block";

    if (mensagemErro) {

        mensagemErro.style.display =
            "none";
    }
}


// ==========================================================
// LIMPAR MENSAGENS
// ==========================================================

function limparMensagem() {

    if (mensagemErro) {

        mensagemErro.textContent =
            "";

        mensagemErro.style.display =
            "none";
    }

    if (mensagemSucesso) {

        mensagemSucesso.textContent =
            "";

        mensagemSucesso.style.display =
            "none";
    }
}


// ==========================================================
// FORMATAR MOEDA
// ==========================================================

function formatarMoeda(
    valor
) {

    return new Intl.NumberFormat(
        "pt-BR",
        {
            style:
                "currency",

            currency:
                "BRL"
        }
    ).format(
        valor
    );
}


// ==========================================================
// FORMATAR DATA
// ==========================================================

function formatarData(
    data
) {

    if (!data) {
        return "-";
    }

    const partes =
        data.split("-");

    if (
        partes.length !== 3
    ) {

        return data;
    }

    return (
        `${partes[2]}/${partes[1]}/${partes[0]}`
    );
}


// ==========================================================
// FORMATAR DURAÇÃO
// ==========================================================

function formatarDuracao(
    minutos
) {

    if (
        minutos < 60
    ) {

        return `${minutos} min`;
    }

    const horas =
        Math.floor(
            minutos / 60
        );

    const minutosRestantes =
        minutos % 60;

    if (
        minutosRestantes === 0
    ) {

        return horas === 1
            ? "1 hora"
            : `${horas} horas`;
    }

    return (
        `${horas}h ${minutosRestantes}min`
    );
}


// ==========================================================
// INICIAIS
// ==========================================================

function obterIniciais(
    nome
) {

    const partes =
        nome
            .trim()
            .split(
                /\s+/
            );

    if (
        partes.length === 1
    ) {

        return partes[0]
            .substring(
                0,
                2
            )
            .toUpperCase();
    }

    return (
        partes[0][0] +
        partes[
            partes.length - 1
        ][0]
    ).toUpperCase();
}


// ==========================================================
// MÁSCARA TELEFONE
// ==========================================================

function aplicarMascaraTelefone(
    evento
) {

    let valor =
        evento.target.value
            .replace(
                /\D/g,
                ""
            );

    if (
        valor.length > 11
    ) {

        valor =
            valor.substring(
                0,
                11
            );
    }

    if (
        valor.length <= 10
    ) {

        valor =
            valor.replace(
                /^(\d{2})(\d)/,
                "($1) $2"
            );

        valor =
            valor.replace(
                /(\d{4})(\d)/,
                "$1-$2"
            );

    } else {

        valor =
            valor.replace(
                /^(\d{2})(\d)/,
                "($1) $2"
            );

        valor =
            valor.replace(
                /(\d{5})(\d)/,
                "$1-$2"
            );
    }

    evento.target.value =
        valor;
}


// ==========================================================
// VALIDAÇÕES DO CLIENTE (RN07)
// Devolvem a mensagem de erro, ou "" quando o valor é válido.
// ==========================================================

function validarNome(
    nome
) {

    const limpo =
        nome.trim().replace(/\s+/g, " ");

    if (
        limpo.length < 3 ||
        limpo.length > 100
    ) {

        return "O nome deve ter entre 3 e 100 caracteres.";
    }

    if (
        !/^[A-Za-zÀ-ÖØ-öø-ÿ' ]+$/.test(limpo)
    ) {

        return "O nome deve conter apenas letras e espaços.";
    }

    return "";
}


function validarTelefone(
    telefone
) {

    if (
        telefone.length !== 10 &&
        telefone.length !== 11
    ) {

        return "Informe o telefone com DDD (10 ou 11 dígitos).";
    }

    if (
        telefone[0] === "0" ||
        telefone[1] === "0"
    ) {

        return "DDD inválido.";
    }

    if (
        telefone.length === 11 &&
        telefone[2] !== "9"
    ) {

        return "Celular com 11 dígitos deve começar com 9 após o DDD.";
    }

    return "";
}


// ==========================================================
// ESCAPAR HTML
// ==========================================================

function escaparHTML(
    texto
) {

    const div =
        document.createElement(
            "div"
        );

    div.textContent =
        texto;

    return div.innerHTML;
}
