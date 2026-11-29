// Painel da equipe (T03 a T06).
// A tela esconde o que o perfil não pode usar, mas quem bloqueia de verdade
// é o servidor (services/permissoes.py): se alguém chamar a rota direto,
// recebe 401 ou 403.
//
// Segurança da sessão (RN25 a RN27):
// - o token do login fica SÓ nesta variável (memória da página). Nada vai
//   para localStorage, sessionStorage ou cookie. Saiu da página, recarregou
//   ou fechou a aba: precisa entrar de novo;
// - ao sair da página o painel avisa o servidor, que apaga a sessão;
// - sem uso por alguns minutos aparece um aviso e, se ninguém responder,
//   o painel sai sozinho (o servidor também expira a sessão).

const $ = id => document.getElementById(id);

const loginCard = $("login-card");
const painel = $("painel");
const topoUsuario = $("topo-usuario");
const mensagemPainel = $("painel-mensagem");
const dataAgenda = $("data-agenda");
const filtroBarbeiro = $("filtro-barbeiro");

let usuario = null;
let token = null;

// Controle de inatividade (RN26). O prazo vem do servidor no login.
const SEGUNDOS_DE_AVISO = 60;
let inatividadeMs = 15 * 60 * 1000;
let ultimoUso = 0;
let relogio = null;

const nomesStatus = {
    AGENDADO: "Agendado",
    CONFIRMADO: "Confirmado",
    CANCELADO: "Cancelado",
    CONCLUIDO: "Concluído",
};

// ----------------------------------------------------------------------
// Utilidades
// ----------------------------------------------------------------------

function dataLocalISO(diasAMais = 0) {
    const data = new Date();
    data.setDate(data.getDate() + diasAMais);
    const local = new Date(data.getTime() - data.getTimezoneOffset() * 60000);
    return local.toISOString().slice(0, 10);
}

function moeda(valor) {
    return Number(valor || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function formatarDataBR(iso) {
    const [ano, mes, dia] = iso.split("-");
    return `${dia}/${mes}/${ano}`;
}

function mostrarMensagem(texto, tipo = "error") {
    mensagemPainel.textContent = texto;
    mensagemPainel.className = `notice ${tipo}`;
    mensagemPainel.hidden = false;
}

function limparMensagem() {
    mensagemPainel.hidden = true;
}

function criar(tag, classe, texto) {
    const elemento = document.createElement(tag);
    if (classe) elemento.className = classe;
    if (texto !== undefined) elemento.textContent = texto;
    return elemento;
}

function botao(texto, classe, aoClicar) {
    const elemento = criar("button", `button button-small ${classe}`, texto);
    elemento.type = "button";
    elemento.addEventListener("click", aoClicar);
    return elemento;
}

async function request(url, opcoes = {}) {
    const cabecalhos = { "Content-Type": "application/json", ...(opcoes.headers || {}) };
    if (token) cabecalhos.Authorization = `Bearer ${token}`;
    const resposta = await fetch(url, { ...opcoes, headers: cabecalhos, cache: "no-store" });
    const dados = await resposta.json().catch(() => ({}));
    if (resposta.ok && token) ultimoUso = Date.now();   // cada ação renova o prazo
    if (!resposta.ok) {
        if (resposta.status === 401 && usuario) {
            encerrarNaTela(dados.erro || "Sua sessão terminou. Entre novamente.");
        }
        const erro = new Error(dados.erro || "Não foi possível concluir a operação.");
        erro.status = resposta.status;
        throw erro;
    }
    return dados;
}

// ----------------------------------------------------------------------
// Login / perfil
// ----------------------------------------------------------------------

function mostrarLogin(mensagem) {
    painel.hidden = true;
    topoUsuario.hidden = true;
    loginCard.hidden = false;
    const erro = $("login-erro");
    erro.hidden = !mensagem;
    if (mensagem) {
        erro.textContent = mensagem;
        erro.className = "notice error";
    }
    $("login-usuario").focus();
}

// Apaga da tela tudo que veio do servidor (agenda, clientes, telefones...),
// para nada ficar visível ou na memória depois de sair.
function limparDadosDaTela() {
    ["resumo", "lista-agendamentos", "lista-bloqueios", "lista-barbeiros", "resultado-relatorio"].forEach(id => {
        $(id).replaceChildren();
    });
    $("periodo-agenda").textContent = "";
    periodoAgenda = "hoje";
    dataAgenda.value = dataLocalISO();
    filtroBarbeiro.replaceChildren(new Option("Todos", ""));
    $("relatorio-barbeiro").replaceChildren(new Option("Barbearia inteira", ""));
    $("form-relatorio").reset();
    $("bloqueio-barbeiro").replaceChildren(new Option("Barbearia inteira", ""));
    $("usuario-nome").textContent = "";
    $("usuario-perfil").textContent = "";
    $("form-bloqueio").reset();
    $("form-barbeiro").reset();
    limparMensagem();
}

// Sai do painel na tela (o servidor já apagou a sessão ou vai apagar).
function encerrarNaTela(mensagem) {
    usuario = null;
    token = null;
    pararRelogio();
    limparDadosDaTela();
    mostrarLogin(mensagem);
}

// ----------------------------------------------------------------------
// Inatividade (RN26)
// ----------------------------------------------------------------------

const aviso = $("aviso-inatividade");

function iniciarRelogio() {
    pararRelogio();
    ultimoUso = Date.now();
    // Confere a cada segundo comparando horários (funciona mesmo se o
    // navegador "congelar" a aba em segundo plano).
    relogio = setInterval(conferirInatividade, 1000);
}

function pararRelogio() {
    if (relogio) clearInterval(relogio);
    relogio = null;
    aviso.hidden = true;
}

function conferirInatividade() {
    if (!token) return;
    const restanteMs = inatividadeMs - (Date.now() - ultimoUso);
    if (restanteMs <= 0) {
        sairDoPainel("Você ficou um tempo sem usar o painel e saiu por segurança. Entre novamente.");
        return;
    }
    const segundos = Math.ceil(restanteMs / 1000);
    if (segundos <= SEGUNDOS_DE_AVISO) {
        $("aviso-segundos").textContent = String(segundos);
        if (aviso.hidden) {
            aviso.hidden = false;
            $("continuar-conectado").focus();
        }
    } else {
        aviso.hidden = true;
    }
}

$("continuar-conectado").addEventListener("click", async () => {
    try {
        await request("/api/painel/eu");   // renova o prazo no servidor
        aviso.hidden = true;
    } catch (erro) {
        // 401: request() já voltou para o login
    }
});

$("sair-agora").addEventListener("click", () => sairDoPainel());

// Avisa o servidor para apagar a sessão e limpa a tela.
function sairDoPainel(mensagem) {
    if (token) {
        // keepalive: o pedido chega ao servidor mesmo se a página estiver fechando
        fetch("/api/painel/logout", {
            method: "POST",
            headers: { Authorization: `Bearer ${token}` },
            keepalive: true,
        }).catch(() => {});
    }
    encerrarNaTela(mensagem);
}

async function entrar(resposta) {
    token = resposta.token;
    usuario = resposta.usuario;
    inatividadeMs = (resposta.inatividade_minutos || 15) * 60 * 1000;
    iniciarRelogio();
    const admin = usuario.perfil === "ADMIN";

    $("usuario-nome").textContent = usuario.nome;
    $("usuario-perfil").textContent = admin ? "ADMINISTRADOR" : "BARBEIRO";
    $("titulo-agenda").textContent = admin ? "Agenda da barbearia" : "Minha agenda";
    document.querySelectorAll(".so-admin").forEach(el => { el.hidden = !admin; });

    loginCard.hidden = true;
    painel.hidden = false;
    topoUsuario.hidden = false;
    trocarAba("aba-agenda");

    if (admin) await carregarSelectsDeBarbeiros();
    carregarAgenda();
}

$("form-login").addEventListener("submit", async evento => {
    evento.preventDefault();
    $("login-erro").hidden = true;
    try {
        const dados = await request("/api/painel/login", {
            method: "POST",
            body: JSON.stringify({
                usuario: $("login-usuario").value,
                senha: $("login-senha").value,
            }),
        });
        $("login-senha").value = "";
        entrar(dados);
    } catch (erro) {
        mostrarLogin(erro.message);
    }
});

$("sair").addEventListener("click", () => sairDoPainel());

// Saiu da página (link para o site, outro endereço, recarregar, fechar a aba):
// a sessão é encerrada no servidor e na tela (RN25).
window.addEventListener("pagehide", () => sairDoPainel());

// Se o navegador trouxer a página de volta da memória (botão Voltar),
// ela já está sem sessão: mostra o login.
window.addEventListener("pageshow", evento => {
    if (evento.persisted) encerrarNaTela();
});

// ----------------------------------------------------------------------
// Abas
// ----------------------------------------------------------------------

function trocarAba(idAba) {
    limparMensagem();
    document.querySelectorAll(".aba").forEach(aba => { aba.hidden = aba.id !== idAba; });
    document.querySelectorAll(".tab").forEach(tab => {
        tab.classList.toggle("active", tab.dataset.aba === idAba);
    });
    if (idAba === "aba-agenda") carregarAgenda();
    if (idAba === "aba-bloqueios") carregarBloqueios();
    if (idAba === "aba-barbeiros") carregarBarbeiros();
    if (idAba === "aba-relatorio") prepararRelatorio();
}

document.querySelectorAll(".tab").forEach(tab => {
    tab.addEventListener("click", () => trocarAba(tab.dataset.aba));
});

// ----------------------------------------------------------------------
// T04 - Agenda
// ----------------------------------------------------------------------

// RF16 / RN28 - a agenda mostra um dia (campo Data) ou um período
// (Esta semana, Este mês, Mês que vem). O servidor calcula as datas do
// período no fuso da barbearia.
let periodoAgenda = "hoje";   // null = o dia escolhido no campo Data

const FORMAS_PAGAMENTO = {
    PIX: "Pix",
    DINHEIRO: "Dinheiro",
    DEBITO: "Cartão de débito",
    CREDITO: "Cartão de crédito",
};

const DIAS_SEMANA = ["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"];

function diaDaSemana(iso) {
    const [ano, mes, dia] = iso.split("-").map(Number);
    return DIAS_SEMANA[new Date(ano, mes - 1, dia).getDay()];
}

function marcarPeriodoAtivo() {
    document.querySelectorAll("[data-periodo]").forEach(botaoPeriodo => {
        const ativo = botaoPeriodo.dataset.periodo === periodoAgenda;
        botaoPeriodo.classList.toggle("ativo", ativo);
        botaoPeriodo.setAttribute("aria-pressed", String(ativo));
    });
}

async function carregarAgenda() {
    const lista = $("lista-agendamentos");
    lista.replaceChildren();
    marcarPeriodoAtivo();
    const parametros = new URLSearchParams(
        periodoAgenda ? { periodo: periodoAgenda } : { data: dataAgenda.value },
    );
    if (filtroBarbeiro.value) parametros.set("barbeiro_id", filtroBarbeiro.value);
    try {
        renderizarAgenda(await request(`/api/painel/agendamentos?${parametros}`));
    } catch (erro) {
        mostrarMensagem(erro.message);
    }
}

function renderizarAgenda(resposta) {
    const agendamentos = resposta.agendamentos;
    const umDia = resposta.de === resposta.ate;
    const ativos = agendamentos.filter(item => item.status !== "CANCELADO");
    const aConfirmar = agendamentos.filter(item => item.status === "AGENDADO").length;
    const total = ativos.reduce((soma, item) => soma + Number(item.total || 0), 0);

    // Mostra de qual dia/período é a lista (ex.: "Este mês · 01/11 a 30/11")
    const nomePeriodo = {
        hoje: "Hoje", amanha: "Amanhã", semana: "Esta semana",
        mes: "Este mês", proximo_mes: "Mês que vem",
    }[periodoAgenda];
    const datas = umDia
        ? `${diaDaSemana(resposta.de)}, ${formatarDataBR(resposta.de)}`
        : `${formatarDataBR(resposta.de)} a ${formatarDataBR(resposta.ate)}`;
    $("periodo-agenda").textContent = nomePeriodo ? `${nomePeriodo} · ${datas}` : datas;
    if (umDia) dataAgenda.value = resposta.de;

    $("resumo").replaceChildren(
        criarResumo("Atendimentos", ativos.length),
        criarResumo("A confirmar", aConfirmar),
        criarResumo("Valor previsto", moeda(total)),
    );

    const lista = $("lista-agendamentos");
    if (agendamentos.length === 0) {
        lista.append(criar("div", "empty-state",
            umDia ? "Nenhum agendamento para esta data." : "Nenhum agendamento neste período."));
        return;
    }
    // Em um período, separa os atendimentos por dia
    let diaAtual = "";
    agendamentos.forEach(item => {
        if (!umDia && item.data !== diaAtual) {
            diaAtual = item.data;
            const doDia = agendamentos.filter(outro => outro.data === diaAtual && outro.status !== "CANCELADO").length;
            const titulo = criar("h2", "dia-agenda", `${diaDaSemana(item.data)}, ${formatarDataBR(item.data)}`);
            titulo.append(criar("span", "", `${doDia} atendimento${doDia === 1 ? "" : "s"}`));
            lista.append(titulo);
        }
        lista.append(criarAgendamento(item));
    });
}

function criarResumo(rotulo, valor) {
    const card = criar("div", "summary-card");
    card.append(criar("span", "", rotulo), criar("strong", "", String(valor)));
    return card;
}

function criarAgendamento(item) {
    const card = criar("article", "appointment-card");
    const horario = criar("div", "appointment-time", item.inicio);

    const detalhes = criar("div", "appointment-details");
    const titulo = criar("strong", "", item.cliente);
    const etiqueta = criar("span", `status status-${item.status}`, nomesStatus[item.status]);
    etiqueta.style.marginLeft = "8px";
    titulo.append(etiqueta);
    const barbeiro = usuario.perfil === "ADMIN" ? `${item.barbeiro} · ` : "";
    detalhes.append(
        titulo,
        criar("p", "", `${barbeiro}${item.servicos || "Serviços não informados"} · ${moeda(item.total)} · até ${item.fim}`),
    );
    detalhes.append(criarLinhaPagamento(item));

    const acoes = criar("div", "appointment-actions");

    if (item.status === "AGENDADO") {
        acoes.append(
            botao("Confirmar e avisar no WhatsApp", "button-whatsapp", () => confirmar(item)),
            botao("Cancelar", "button-danger", () => mudarStatus(item, "CANCELADO")),
        );
    } else if (item.status === "CONFIRMADO") {
        const reenviar = criar("a", "button button-small button-quiet", "Reenviar WhatsApp");
        reenviar.href = item.whatsapp_link;
        reenviar.target = "_blank";
        reenviar.rel = "noopener";
        acoes.append(
            reenviar,
            botao("Concluir", "button-primary", () => mudarStatus(item, "CONCLUIDO")),
            botao("Cancelar", "button-danger", () => mudarStatus(item, "CANCELADO")),
        );
    }

    card.append(horario, detalhes, acoes);
    return card;
}

// RF18 - forma de pagamento. Se o cliente pagou de outro jeito,
// o barbeiro troca aqui (o relatório usa o valor certo).
function criarLinhaPagamento(item) {
    const linha = criar("p", "linha-pagamento");
    if (item.status === "CANCELADO") {
        linha.textContent = `Pagamento: ${item.forma_pagamento_nome}`;
        return linha;
    }
    const rotulo = criar("label", "", "Pagamento:");
    const seletor = document.createElement("select");
    seletor.id = `pagamento-${item.id}`;
    rotulo.htmlFor = seletor.id;
    if (!item.forma_pagamento) seletor.append(new Option("Não informado", ""));
    Object.entries(FORMAS_PAGAMENTO).forEach(([codigo, nome]) => seletor.append(new Option(nome, codigo)));
    seletor.value = item.forma_pagamento || "";
    seletor.addEventListener("change", () => mudarPagamento(item, seletor));
    linha.append(rotulo, seletor);
    return linha;
}

async function mudarPagamento(item, seletor) {
    limparMensagem();
    try {
        const resposta = await request(`/api/painel/agendamentos/${item.id}/pagamento`, {
            method: "PATCH",
            body: JSON.stringify({ forma_pagamento: seletor.value }),
        });
        item.forma_pagamento = resposta.forma_pagamento;
        mostrarMensagem(`Pagamento de ${item.cliente} alterado para ${resposta.forma_pagamento_nome}.`, "success");
    } catch (erro) {
        seletor.value = item.forma_pagamento || "";
        mostrarMensagem(erro.message);
    }
}

// RF09 - confirma e abre o WhatsApp da barbearia na conversa do cliente.
// A aba é aberta já no clique: se abrisse só depois da resposta do servidor,
// o navegador poderia bloquear como pop-up.
async function confirmar(item) {
    limparMensagem();
    const aba = window.open("", "_blank");
    try {
        const resposta = await request(`/api/painel/agendamentos/${item.id}`, {
            method: "PATCH",
            body: JSON.stringify({ status: "CONFIRMADO" }),
        });
        if (aba) {
            aba.opener = null;
            aba.location.href = resposta.whatsapp_link;
            mostrarMensagem(`Agendamento de ${item.cliente} confirmado. Envie a mensagem no WhatsApp.`, "success");
        } else {
            mostrarMensagemComLink(item.cliente, resposta.whatsapp_link);
        }
        carregarAgenda();
    } catch (erro) {
        if (aba) aba.close();
        mostrarMensagem(erro.message);
    }
}

function mostrarMensagemComLink(cliente, link) {
    mensagemPainel.replaceChildren(
        document.createTextNode(`Agendamento de ${cliente} confirmado. O navegador bloqueou a janela: `),
    );
    const a = criar("a", "", "abrir o WhatsApp");
    a.href = link;
    a.target = "_blank";
    a.rel = "noopener";
    mensagemPainel.append(a);
    mensagemPainel.className = "notice success";
    mensagemPainel.hidden = false;
}

async function mudarStatus(item, novoStatus) {
    if (novoStatus === "CANCELADO" &&
        !window.confirm(`Cancelar o atendimento de ${item.cliente}? Essa ação não pode ser desfeita.`)) {
        return;
    }
    limparMensagem();
    try {
        await request(`/api/painel/agendamentos/${item.id}`, {
            method: "PATCH",
            body: JSON.stringify({ status: novoStatus }),
        });
        carregarAgenda();
    } catch (erro) {
        mostrarMensagem(erro.message);
    }
}

dataAgenda.value = dataLocalISO();
dataAgenda.addEventListener("change", () => {
    if (!dataAgenda.value) return;
    periodoAgenda = null;   // escolheu um dia no calendário
    carregarAgenda();
});
filtroBarbeiro.addEventListener("change", carregarAgenda);
document.querySelectorAll("[data-periodo]").forEach(botaoPeriodo => {
    botaoPeriodo.addEventListener("click", () => {
        periodoAgenda = botaoPeriodo.dataset.periodo;
        carregarAgenda();
    });
});

// ----------------------------------------------------------------------
// T06 - Bloqueios
// ----------------------------------------------------------------------

async function carregarBloqueios() {
    const lista = $("lista-bloqueios");
    lista.replaceChildren();
    try {
        const bloqueios = await request("/api/painel/bloqueios");
        if (bloqueios.length === 0) {
            lista.append(criar("div", "empty-state", "Nenhum horário bloqueado."));
            return;
        }
        bloqueios.forEach(item => {
            const card = criar("article", "appointment-card");
            const detalhes = criar("div", "appointment-details");
            detalhes.append(
                criar("strong", "", item.motivo),
                criar("p", "", `${item.barbeiro} · ${item.inicio} às ${item.fim}`),
            );
            const acoes = criar("div", "appointment-actions");
            if (item.pode_remover) {
                acoes.append(botao("Remover", "button-danger", () => removerBloqueio(item)));
            }
            card.append(criar("div", "appointment-time", formatarDataBR(item.data).slice(0, 5)), detalhes, acoes);
            lista.append(card);
        });
    } catch (erro) {
        mostrarMensagem(erro.message);
    }
}

$("form-bloqueio").addEventListener("submit", async evento => {
    evento.preventDefault();
    limparMensagem();
    const dados = {
        data: $("bloqueio-data").value,
        inicio: $("bloqueio-inicio").value,
        fim: $("bloqueio-fim").value,
        motivo: $("bloqueio-motivo").value,
    };
    if (usuario.perfil === "ADMIN") dados.barbeiro_id = $("bloqueio-barbeiro").value || null;
    try {
        await request("/api/painel/bloqueios", { method: "POST", body: JSON.stringify(dados) });
        evento.target.reset();
        $("bloqueio-data").value = dataLocalISO();
        mostrarMensagem("Horário bloqueado.", "success");
        carregarBloqueios();
    } catch (erro) {
        mostrarMensagem(erro.message);
    }
});

async function removerBloqueio(item) {
    if (!window.confirm(`Remover o bloqueio "${item.motivo}"?`)) return;
    try {
        await request(`/api/painel/bloqueios/${item.id}`, { method: "DELETE" });
        carregarBloqueios();
    } catch (erro) {
        mostrarMensagem(erro.message);
    }
}

$("bloqueio-data").value = dataLocalISO();
$("bloqueio-data").min = dataLocalISO();

// ----------------------------------------------------------------------
// T07 - Relatório (só ADMIN) - RF17, RN29, RN30
// ----------------------------------------------------------------------

function intervaloRelatorio(periodo) {
    const hoje = new Date();
    const iso = data => {
        const local = new Date(data.getTime() - data.getTimezoneOffset() * 60000);
        return local.toISOString().slice(0, 10);
    };
    if (periodo === "hoje") return [iso(hoje), iso(hoje)];
    if (periodo === "semana") {
        const segunda = new Date(hoje);
        segunda.setDate(hoje.getDate() - ((hoje.getDay() + 6) % 7));
        const domingo = new Date(segunda);
        domingo.setDate(segunda.getDate() + 6);
        return [iso(segunda), iso(domingo)];
    }
    if (periodo === "mes_passado") {
        return [iso(new Date(hoje.getFullYear(), hoje.getMonth() - 1, 1)),
                iso(new Date(hoje.getFullYear(), hoje.getMonth(), 0))];
    }
    // "mes" (padrão)
    return [iso(new Date(hoje.getFullYear(), hoje.getMonth(), 1)),
            iso(new Date(hoje.getFullYear(), hoje.getMonth() + 1, 0))];
}

function usarPeriodoRelatorio(periodo) {
    const [de, ate] = intervaloRelatorio(periodo);
    $("relatorio-de").value = de;
    $("relatorio-ate").value = ate;
}

function prepararRelatorio() {
    if (!$("relatorio-de").value) usarPeriodoRelatorio("mes");
}

document.querySelectorAll("[data-rel-periodo]").forEach(botaoPeriodo => {
    botaoPeriodo.addEventListener("click", () => {
        usarPeriodoRelatorio(botaoPeriodo.dataset.relPeriodo);
        gerarRelatorio();
    });
});

$("form-relatorio").addEventListener("submit", evento => {
    evento.preventDefault();
    gerarRelatorio();
});

async function gerarRelatorio() {
    limparMensagem();
    const resultado = $("resultado-relatorio");
    resultado.replaceChildren(criar("div", "empty-state", "Gerando relatório..."));
    const parametros = new URLSearchParams({
        de: $("relatorio-de").value,
        ate: $("relatorio-ate").value,
    });
    if ($("relatorio-barbeiro").value) parametros.set("barbeiro_id", $("relatorio-barbeiro").value);
    if ($("relatorio-pagamento").value) parametros.set("forma_pagamento", $("relatorio-pagamento").value);
    try {
        renderizarRelatorio(await request(`/api/painel/relatorio?${parametros}`));
    } catch (erro) {
        resultado.replaceChildren();
        mostrarMensagem(erro.message);
    }
}

function centavos(valor) {
    return moeda(Number(valor || 0) / 100);
}

function renderizarRelatorio(relatorio) {
    const { filtros, itens, totais } = relatorio;
    const resultado = $("resultado-relatorio");
    resultado.replaceChildren();

    // Cabeçalho: o que foi filtrado
    const cabecalho = criar("div", "relatorio-cabecalho");
    const quem = filtros.barbeiro ? `Barbeiro: ${filtros.barbeiro}` : "Barbearia inteira";
    const pagamento = filtros.forma_pagamento_nome ? ` · Pagamento: ${filtros.forma_pagamento_nome}` : "";
    cabecalho.append(
        criar("strong", "", `${formatarDataBR(filtros.de)} a ${formatarDataBR(filtros.ate)}`),
        criar("span", "muted", `${quem}${pagamento}`),
    );
    const imprimir = botao("Imprimir / salvar PDF", "button-quiet", () => window.print());
    imprimir.classList.add("nao-imprimir");
    cabecalho.append(imprimir);
    resultado.append(cabecalho);

    const resumo = criar("div", "summary-grid");
    resumo.append(
        criarResumo("Atendimentos", totais.atendimentos),
        criarResumo("Faturamento", centavos(totais.faturamento_centavos)),
        criarResumo("Cancelados", totais.cancelados),
    );
    resultado.append(resumo);

    // Lista de tudo o que foi feito no período
    resultado.append(criar("h2", "titulo-relatorio", "Atendimentos do período"));
    if (itens.length === 0) {
        resultado.append(criar("div", "empty-state", "Nenhum atendimento neste período com esses filtros."));
    } else {
        const caixa = criar("div", "tabela-caixa");
        const tabela = criar("table", "tabela-relatorio");
        const colunas = ["Data", "Hora", "Barbeiro", "Cliente", "Serviços", "Pagamento", "Valor", "Situação"];
        const cabecalhoTabela = document.createElement("thead");
        const linhaCabecalho = document.createElement("tr");
        colunas.forEach(coluna => {
            const th = criar("th", "", coluna);
            th.scope = "col";
            linhaCabecalho.append(th);
        });
        cabecalhoTabela.append(linhaCabecalho);
        const corpo = document.createElement("tbody");
        itens.forEach(item => {
            const linha = criar("tr", item.status === "CANCELADO" || item.status === "AGENDADO" ? "fora-da-soma" : "");
            const situacao = criar("td");
            situacao.append(criar("span", `status status-${item.status}`, nomesStatus[item.status]));
            linha.append(
                criar("td", "", formatarDataBR(item.data)),
                criar("td", "", item.horario),
                criar("td", "", item.barbeiro),
                criar("td", "", item.cliente),
                criar("td", "", item.servicos || "-"),
                criar("td", "", item.forma_pagamento_nome),
                criar("td", "valor", centavos(item.total_centavos)),
                situacao,
            );
            corpo.append(linha);
        });
        tabela.append(cabecalhoTabela, corpo);
        caixa.append(tabela);
        resultado.append(caixa);
    }

    // Totais no final (Corte = 56, Barba = 85...)
    resultado.append(criar("h2", "titulo-relatorio", "Totais"));
    const blocos = criar("div", "totais-grid");
    blocos.append(criarBlocoTotais(
        "Por serviço",
        totais.por_servico.map(linha => [linha.servico, linha.quantidade, linha.valor_centavos]),
    ));
    blocos.append(criarBlocoTotais(
        "Por forma de pagamento",
        totais.por_pagamento.map(linha => [linha.nome, linha.quantidade, linha.valor_centavos]),
    ));
    if (!filtros.barbeiro) {
        blocos.append(criarBlocoTotais(
            "Por barbeiro",
            totais.por_barbeiro.map(linha => [linha.barbeiro, linha.quantidade, linha.valor_centavos]),
        ));
    }
    resultado.append(blocos);

    const observacao = [
        "Entram na soma só os atendimentos confirmados e concluídos.",
        totais.cancelados ? `${totais.cancelados} cancelado(s)` : "",
        totais.nao_confirmados ? `${totais.nao_confirmados} ainda não confirmado(s)` : "",
    ].filter(Boolean);
    resultado.append(criar("p", "muted observacao-relatorio",
        observacao.length > 1
            ? `${observacao[0]} Ficaram de fora: ${observacao.slice(1).join(" e ")}.`
            : observacao[0]));
}

function criarBlocoTotais(titulo, linhas) {
    const bloco = criar("section", "bloco-totais");
    bloco.append(criar("h3", "", titulo));
    const lista = criar("dl", "");
    if (linhas.length === 0) {
        bloco.append(criar("p", "muted", "Nada no período."));
        return bloco;
    }
    linhas.forEach(([nome, qtd, centavosLinha]) => {
        const item = criar("div", qtd ? "" : "zerado");
        item.append(criar("dt", "", nome), criar("dd", "", `= ${qtd}`), criar("dd", "valor", centavos(centavosLinha)));
        lista.append(item);
    });
    bloco.append(lista);
    return bloco;
}

// ----------------------------------------------------------------------
// T05 - Barbeiros (só ADMIN)
// ----------------------------------------------------------------------

async function carregarSelectsDeBarbeiros() {
    const todos = await request("/api/painel/barbeiros");
    const barbeiros = todos.filter(b => b.ativo);
    [[filtroBarbeiro, "Todos"], [$("bloqueio-barbeiro"), "Barbearia inteira"]].forEach(([select, primeiro]) => {
        select.replaceChildren(new Option(primeiro, ""));
        barbeiros.forEach(b => select.append(new Option(b.nome, b.id)));
    });
    // No relatório entram também os inativos (o histórico deles continua valendo)
    const relatorio = $("relatorio-barbeiro");
    const escolhido = relatorio.value;
    relatorio.replaceChildren(new Option("Barbearia inteira", ""));
    todos.forEach(b => relatorio.append(new Option(b.ativo ? b.nome : `${b.nome} (inativo)`, b.id)));
    relatorio.value = escolhido;
}

async function carregarBarbeiros() {
    const lista = $("lista-barbeiros");
    lista.replaceChildren();
    try {
        const barbeiros = await request("/api/painel/barbeiros");
        barbeiros.forEach(item => {
            const card = criar("article", `appointment-card${item.ativo ? "" : " inativo"}`);
            const detalhes = criar("div", "appointment-details");
            detalhes.append(
                criar("strong", "", item.nome),
                criar("p", "", `usuário: ${item.usuario} · ${item.perfil === "ADMIN" ? "Administrador" : "Barbeiro"} · ${item.ativo ? "ativo" : "inativo"}`),
            );
            const acoes = criar("div", "appointment-actions");
            // RF15 - foto que aparece para o cliente na escolha do barbeiro
            acoes.append(botao(item.foto_url ? "Trocar foto" : "Enviar foto", "button-quiet",
                () => escolherFoto(item)));
            if (item.foto_url) {
                acoes.append(botao("Remover foto", "button-quiet", () => removerFoto(item)));
            }
            if (item.id !== usuario.id) {
                acoes.append(item.ativo
                    ? botao("Inativar", "button-danger", () => alterarSituacao(item, false))
                    : botao("Reativar", "button-quiet", () => alterarSituacao(item, true)));
            }
            card.append(fotoDoBarbeiro(item), detalhes, acoes);
            lista.append(card);
        });
    } catch (erro) {
        mostrarMensagem(erro.message);
    }
}

$("form-barbeiro").addEventListener("submit", async evento => {
    evento.preventDefault();
    limparMensagem();
    try {
        const novo = await request("/api/painel/barbeiros", {
            method: "POST",
            body: JSON.stringify({
                nome: $("barbeiro-nome").value,
                usuario: $("barbeiro-usuario").value,
                senha: $("barbeiro-senha").value,
            }),
        });
        evento.target.reset();
        mostrarMensagem(`${novo.nome} cadastrado. Passe o usuário "${novo.usuario}" e a senha para ele.`, "success");
        carregarBarbeiros();
        carregarSelectsDeBarbeiros();
    } catch (erro) {
        mostrarMensagem(erro.message);
    }
});

// ----------------------------------------------------------------------
// Foto do barbeiro (RF15, RN24) - só o ADMIN vê esta aba
// ----------------------------------------------------------------------

const TIPOS_FOTO = ["image/jpeg", "image/png", "image/webp"];
const TAMANHO_MAXIMO_FOTO = 2 * 1024 * 1024;

function fotoDoBarbeiro(item) {
    const bolinha = criar("div", "foto-barbeiro-painel");
    if (item.foto_url) {
        const imagem = document.createElement("img");
        imagem.src = item.foto_url;
        imagem.alt = `Foto de ${item.nome}`;
        bolinha.append(imagem);
    } else {
        const partes = item.nome.trim().split(/\s+/);
        bolinha.textContent = (partes[0][0] + (partes.length > 1 ? partes[partes.length - 1][0] : "")).toUpperCase();
    }
    return bolinha;
}

function escolherFoto(item) {
    const entrada = document.createElement("input");
    entrada.type = "file";
    entrada.accept = TIPOS_FOTO.join(",");
    entrada.addEventListener("change", () => {
        if (entrada.files[0]) enviarFoto(item, entrada.files[0]);
    });
    entrada.click();
}

async function enviarFoto(item, arquivo) {
    limparMensagem();
    // Aviso rápido na tela; o servidor confere de novo (RN24)
    if (!TIPOS_FOTO.includes(arquivo.type)) {
        mostrarMensagem("Envie uma imagem JPG, PNG ou WEBP.");
        return;
    }
    if (arquivo.size > TAMANHO_MAXIMO_FOTO) {
        mostrarMensagem("A foto pode ter no máximo 2 MB.");
        return;
    }
    try {
        await request(`/api/painel/barbeiros/${item.id}/foto`, {
            method: "PUT",
            headers: { "Content-Type": arquivo.type },
            body: arquivo,
        });
        mostrarMensagem(`Foto de ${item.nome} atualizada.`, "success");
        carregarBarbeiros();
    } catch (erro) {
        mostrarMensagem(erro.message);
    }
}

async function removerFoto(item) {
    if (!window.confirm(`Remover a foto de ${item.nome}? No site vão aparecer as iniciais.`)) {
        return;
    }
    try {
        await request(`/api/painel/barbeiros/${item.id}/foto`, { method: "DELETE" });
        carregarBarbeiros();
    } catch (erro) {
        mostrarMensagem(erro.message);
    }
}

async function alterarSituacao(item, ativo) {
    if (!ativo && !window.confirm(`Inativar ${item.nome}? Ele não conseguirá mais entrar nem receber agendamentos.`)) {
        return;
    }
    try {
        await request(`/api/painel/barbeiros/${item.id}`, {
            method: "PATCH",
            body: JSON.stringify({ ativo }),
        });
        carregarBarbeiros();
        carregarSelectsDeBarbeiros();
    } catch (erro) {
        mostrarMensagem(erro.message);
    }
}

// ----------------------------------------------------------------------
// Início: sempre pede login (a sessão não sobrevive a sair da página)
// ----------------------------------------------------------------------

mostrarLogin();
