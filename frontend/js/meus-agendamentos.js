// "Meus agendamentos" (RF21): o cliente vê e cancela os próprios horários, sem login.
//
// Como o site acha os horários do cliente:
// 1. Mesmo celular: ao agendar, o token secreto do agendamento fica guardado
//    neste navegador (localStorage). Abriu "Meus agendamentos", ele aparece
//    sozinho, sem digitar nada.
// 2. Outro celular: telefone + código curto (RN40), que aparece na tela de
//    confirmação e na mensagem do WhatsApp. Depois de achar, este celular
//    também passa a lembrar.
// 3. Link da mensagem do WhatsApp (/cancelar/<token>): abre esta janela já
//    com o horário (RN39).
// Pelo site o cliente cancela até 2 horas antes; depois disso aparece o
// botão para falar com a barbearia (RN38). Quem decide é sempre o servidor.

(function () {

    const CHAVE = "bavarus-meus-agendamentos";
    const MAXIMO_GUARDADOS = 20;
    const DIAS = ["domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"];

    const MOTIVOS = [
        ["", "Prefiro não dizer"],
        ["imprevisto", "Tive um imprevisto"],
        ["outro_horario", "Vou marcar outro horário"],
        ["trabalho", "Compromisso de trabalho"],
        ["saude", "Não estou me sentindo bem"],
        ["outro", "Outro motivo"],
    ];

    const $ = id => document.getElementById(id);
    const janela = $("meus-agendamentos");
    const lista = $("ma-lista");
    const vazio = $("ma-vazio");
    const carregando = $("ma-carregando");
    const mensagem = $("ma-mensagem");
    const outroCelular = $("ma-outro-celular");
    const formCodigo = $("ma-form-codigo");
    const erroCodigo = $("ma-erro-codigo");
    const campoTelefone = $("ma-telefone");
    const campoCodigo = $("ma-codigo");

    let focoAntes = null;

    // ------------------------------------------------------------------
    // localStorage (pode falhar em aba anônima: aí só funciona o código)
    // ------------------------------------------------------------------

    function lerGuardados() {
        try {
            const valor = JSON.parse(localStorage.getItem(CHAVE) || "[]");
            return Array.isArray(valor) ? valor.filter(t => typeof t === "string") : [];
        } catch (erro) {
            return [];
        }
    }

    function gravarGuardados(tokens) {
        try {
            const unicos = [...new Set(tokens)].slice(-MAXIMO_GUARDADOS);
            localStorage.setItem(CHAVE, JSON.stringify(unicos));
        } catch (erro) {
            // sem localStorage: segue sem lembrar
        }
    }

    function guardar(token) {
        if (!token) return;
        gravarGuardados([...lerGuardados().filter(t => t !== token), token]);
    }

    // ------------------------------------------------------------------
    // Utilidades
    // ------------------------------------------------------------------

    function criar(tag, classe, texto) {
        const elemento = document.createElement(tag);
        if (classe) elemento.className = classe;
        if (texto !== undefined) elemento.textContent = texto;
        return elemento;
    }

    function dataPorExtenso(iso) {
        const [ano, mes, dia] = iso.split("-").map(Number);
        const data = new Date(ano, mes - 1, dia);
        const nome = DIAS[data.getDay()];
        return `${nome[0].toUpperCase()}${nome.slice(1)}, ${String(dia).padStart(2, "0")}/${String(mes).padStart(2, "0")}`;
    }

    function moeda(valor) {
        return Number(valor || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
    }

    function mostrarMensagem(texto, tipo) {
        mensagem.textContent = texto;
        mensagem.className = `ma-mensagem ${tipo || ""}`;
        mensagem.hidden = !texto;
    }

    async function chamar(url, opcoes) {
        const resposta = await fetch(url, {
            cache: "no-store",
            headers: { "Content-Type": "application/json" },
            ...opcoes,
        });
        const dados = await resposta.json().catch(() => ({}));
        if (!resposta.ok) {
            throw new Error(dados.erro || "Não foi possível falar com a barbearia agora. Tente de novo.");
        }
        return dados;
    }

    // ------------------------------------------------------------------
    // Abrir / fechar
    // ------------------------------------------------------------------

    function abrir() {
        focoAntes = document.activeElement;
        janela.hidden = false;
        document.body.classList.add("ma-aberta");
        $("ma-titulo").focus({ preventScroll: true });
    }

    function fechar() {
        janela.hidden = true;
        document.body.classList.remove("ma-aberta");
        // Tira o link secreto da barra de endereço (ele já está guardado)
        if (location.pathname !== "/") history.replaceState(null, "", "/");
        if (focoAntes && focoAntes.focus) focoAntes.focus();
    }

    $("ma-fechar").addEventListener("click", fechar);
    janela.addEventListener("click", evento => {
        if (evento.target === janela) fechar();
    });
    document.addEventListener("keydown", evento => {
        if (evento.key === "Escape" && !janela.hidden) fechar();
    });

    $("link-meus-agendamentos").addEventListener("click", evento => {
        evento.preventDefault();
        abrirMeusAgendamentos();
    });

    // ------------------------------------------------------------------
    // Carregar e mostrar
    // ------------------------------------------------------------------

    async function abrirMeusAgendamentos(tokenDoLink) {
        abrir();
        mostrarMensagem("");
        lista.replaceChildren();
        vazio.hidden = true;
        outroCelular.open = false;
        carregando.hidden = false;

        try {
            let doLink = null;
            if (tokenDoLink) {
                // Veio pelo link da mensagem: esse horário aparece primeiro
                doLink = await chamar(`/api/cancelamento/${encodeURIComponent(tokenDoLink)}`);
                guardar(doLink.token);
            }
            const tokens = lerGuardados();
            let itens = [];
            if (tokens.length) {
                const dados = await chamar("/api/meus-agendamentos", {
                    method: "POST",
                    body: JSON.stringify({ tokens }),
                });
                itens = dados.agendamentos;
                // O servidor devolve só os que ainda não passaram: o resto sai da lista
                gravarGuardados(itens.map(item => item.token));
            }
            if (doLink) {
                // O do link vem em primeiro, mesmo se já tiver passado ou sido cancelado
                itens = [doLink, ...itens.filter(item => item.token !== doLink.token)];
            }
            mostrarLista(itens);
        } catch (erro) {
            mostrarMensagem(erro.message, "erro");
            vazio.hidden = false;
            outroCelular.open = true;
        } finally {
            carregando.hidden = true;
        }
    }

    function mostrarLista(itens) {
        lista.replaceChildren(...itens.map(criarCartao));
        vazio.hidden = itens.length > 0;
        if (!itens.length) outroCelular.open = true;
    }

    function criarCartao(item) {
        const cartao = criar("article", `ma-cartao status-${item.status.toLowerCase()}`);

        const topo = criar("div", "ma-cartao-topo");
        topo.append(
            criar("strong", "ma-quando", `${dataPorExtenso(item.data)} às ${item.inicio}`),
            criar("span", "ma-status", item.status_nome)
        );

        const detalhes = criar("dl", "ma-detalhes");
        [
            ["Barbeiro", item.barbeiro],
            ["Serviços", item.servicos || "-"],
            ["Total", moeda(item.total)],
            ["Código", item.codigo || "-"],
        ].forEach(([rotulo, valor]) => {
            const linha = criar("div");
            linha.append(criar("dt", "", rotulo), criar("dd", "", valor));
            detalhes.append(linha);
        });

        const acoes = criar("div", "ma-acoes");
        cartao.append(topo, detalhes, acoes);
        preencherAcoes(item, cartao, acoes);
        return cartao;
    }

    function preencherAcoes(item, cartao, acoes) {
        acoes.replaceChildren();

        if (item.pode_cancelar) {
            const botao = criar("button", "ma-btn-cancelar", "Cancelar agendamento");
            botao.type = "button";
            botao.addEventListener("click", () => pedirConfirmacao(item, cartao, acoes));
            acoes.append(botao);
            return;
        }

        if (item.aviso) acoes.append(criar("p", "ma-aviso", item.aviso));

        if (item.whatsapp_barbearia) {
            // RN38 - perto do horário: fala com a barbearia
            const link = criar("a", "ma-btn-whats", "Falar com a barbearia no WhatsApp");
            link.href = item.whatsapp_barbearia;
            link.target = "_blank";
            link.rel = "noopener";
            acoes.append(link);
        } else if (item.status === "AGENDADO" || item.status === "CONFIRMADO") {
            const fimDoHorario = new Date(`${item.data}T${item.fim}`);
            if (fimDoHorario > new Date()) {
                acoes.append(criar("p", "ma-aviso", "Ligue ou passe na barbearia para cancelar."));
            }
        }

        if (item.status === "CANCELADO") {
            const novo = criar("button", "ma-btn-novo", "Agendar outro horário");
            novo.type = "button";
            novo.addEventListener("click", () => {
                fechar();
                if (typeof abrirEscolhaBarbeiro === "function") abrirEscolhaBarbeiro();
            });
            acoes.append(novo);
        }
    }

    // ------------------------------------------------------------------
    // Cancelar
    // ------------------------------------------------------------------

    function pedirConfirmacao(item, cartao, acoes) {
        acoes.replaceChildren();
        const caixa = criar("div", "ma-confirmar");
        caixa.append(criar("p", "ma-pergunta", "Tem certeza que quer cancelar este horário?"));

        const rotulo = criar("label", "ma-rotulo-motivo", "Quer contar o motivo? (opcional)");
        const escolha = criar("select", "ma-motivo");
        const idCampo = `ma-motivo-${item.token.slice(0, 8)}`;
        escolha.id = idCampo;
        rotulo.htmlFor = idCampo;
        MOTIVOS.forEach(([valor, texto]) => escolha.append(new Option(texto, valor)));

        const erro = criar("p", "ma-erro");
        erro.hidden = true;
        erro.setAttribute("role", "alert");

        const sim = criar("button", "ma-btn-confirmar", "Sim, cancelar");
        sim.type = "button";
        const voltar = criar("button", "ma-btn-voltar", "Não, manter horário");
        voltar.type = "button";
        voltar.addEventListener("click", () => preencherAcoes(item, cartao, acoes));

        sim.addEventListener("click", async () => {
            sim.disabled = true;
            voltar.disabled = true;
            sim.textContent = "Cancelando...";
            erro.hidden = true;
            try {
                const dados = await chamar(`/api/cancelamento/${encodeURIComponent(item.token)}`, {
                    method: "POST",
                    body: JSON.stringify({ motivo: escolha.value }),
                });
                const novoCartao = criarCartao(dados.agendamento);
                cartao.replaceWith(novoCartao);
                mostrarMensagem(dados.mensagem, "sucesso");
                $("ma-titulo").focus({ preventScroll: true });
            } catch (falha) {
                erro.textContent = falha.message;
                erro.hidden = false;
                sim.disabled = false;
                voltar.disabled = false;
                sim.textContent = "Sim, cancelar";
                // Pode ter passado do limite de 2h enquanto a tela estava aberta
                try {
                    const atual = await chamar(`/api/cancelamento/${encodeURIComponent(item.token)}`);
                    if (!atual.pode_cancelar) {
                        const novoCartao = criarCartao(atual);
                        cartao.replaceWith(novoCartao);
                        mostrarMensagem(falha.message, "erro");
                    }
                } catch (ignorado) { /* mantém a mensagem de erro */ }
            }
        });

        const botoes = criar("div", "ma-botoes");
        botoes.append(sim, voltar);
        caixa.append(rotulo, escolha, erro, botoes);
        acoes.append(caixa);
        sim.focus();
    }

    // ------------------------------------------------------------------
    // Outro celular: telefone + código (RN40)
    // ------------------------------------------------------------------

    campoTelefone.addEventListener("input", () => {
        const digitos = campoTelefone.value.replace(/\D/g, "").slice(0, 11);
        let valor = digitos.replace(/^(\d{2})(\d)/, "($1) $2");
        valor = valor.replace(digitos.length > 10 ? /(\d{5})(\d)/ : /(\d{4})(\d)/, "$1-$2");
        campoTelefone.value = valor;
    });

    campoCodigo.addEventListener("input", () => {
        campoCodigo.value = campoCodigo.value.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 4);
    });

    formCodigo.addEventListener("submit", async evento => {
        evento.preventDefault();
        erroCodigo.hidden = true;
        const telefone = campoTelefone.value.replace(/\D/g, "");
        const codigo = campoCodigo.value.trim();
        if (telefone.length < 10) {
            erroCodigo.textContent = "Digite o telefone com DDD.";
            erroCodigo.hidden = false;
            campoTelefone.focus();
            return;
        }
        if (codigo.length !== 4) {
            erroCodigo.textContent = "O código tem 4 letras/números.";
            erroCodigo.hidden = false;
            campoCodigo.focus();
            return;
        }

        const botao = $("ma-buscar");
        botao.disabled = true;
        botao.textContent = "Buscando...";
        try {
            const dados = await chamar("/api/meus-agendamentos/codigo", {
                method: "POST",
                body: JSON.stringify({ telefone, codigo }),
            });
            // A partir de agora este celular também lembra
            dados.agendamentos.forEach(item => guardar(item.token));
            formCodigo.reset();
            outroCelular.open = false;
            mostrarLista(dados.agendamentos);
            mostrarMensagem(
                dados.agendamentos.length
                    ? "Achamos! Agora este celular também vai lembrar dos seus horários."
                    : "Código certo, mas você não tem nenhum horário pela frente.",
                "sucesso"
            );
        } catch (erro) {
            erroCodigo.textContent = erro.message;
            erroCodigo.hidden = false;
        } finally {
            botao.disabled = false;
            botao.textContent = "Buscar meus horários";
        }
    });

    // ------------------------------------------------------------------
    // Chamado pelo app.js quando o agendamento dá certo
    // ------------------------------------------------------------------

    window.BavarusMeus = { guardar, abrir: abrirMeusAgendamentos };

    // Página aberta por /cancelar/<token> ou /meus-agendamentos
    const caminho = location.pathname;
    if (caminho.startsWith("/cancelar/")) {
        const token = decodeURIComponent(caminho.slice("/cancelar/".length));
        abrirMeusAgendamentos(token);
    } else if (caminho === "/meus-agendamentos") {
        abrirMeusAgendamentos();
    }
})();
