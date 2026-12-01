-- ==========================================================
-- BAVARUS Barbeiros - estrutura do banco (MySQL 8 / MariaDB 10.5+)
-- Executar uma vez no banco vazio (local ou AlwaysData).
-- ==========================================================

SET NAMES utf8mb4;

-- ----------------------------------------------------------
-- barbeiros: profissionais que atendem e também os usuários do painel
-- perfil: BARBEIRO (vê e altera só a própria agenda)
--         ADMIN    (o dono: faz tudo e cadastra barbeiros) - RN15 a RN17
-- RN12: não são excluídos quando têm histórico, apenas inativados (ativo = 0)
-- RN18: a senha nunca é gravada, apenas o hash
-- foto: nome do arquivo em uploads/barbeiros (RF15); NULL = sem foto
-- tentativas_login / bloqueado_ate: 5 senhas erradas seguidas bloqueiam
--   o login por 15 minutos (RN32); acertar a senha zera a contagem
-- ----------------------------------------------------------
CREATE TABLE barbeiros (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome        VARCHAR(100) NOT NULL,
    usuario     VARCHAR(30)  NOT NULL,
    senha_hash  VARCHAR(255) NOT NULL,
    perfil      ENUM('BARBEIRO', 'ADMIN') NOT NULL DEFAULT 'BARBEIRO',
    foto        VARCHAR(120) NULL,
    ativo       TINYINT(1)   NOT NULL DEFAULT 1,
    tentativas_login TINYINT UNSIGNED NOT NULL DEFAULT 0,
    bloqueado_ate    DATETIME NULL,
    criado_em   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_barbeiros_nome    UNIQUE (nome),
    CONSTRAINT uq_barbeiros_usuario UNIQUE (usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------
-- servicos: catálogo com preço (em centavos) e duração
-- ----------------------------------------------------------
CREATE TABLE servicos (
    id               INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome             VARCHAR(80)  NOT NULL,
    preco_centavos   INT UNSIGNED NOT NULL,
    duracao_minutos  SMALLINT UNSIGNED NOT NULL,
    ativo            TINYINT(1)   NOT NULL DEFAULT 1,
    CONSTRAINT uq_servicos_nome UNIQUE (nome),
    CONSTRAINT ck_servicos_preco   CHECK (preco_centavos > 0),
    CONSTRAINT ck_servicos_duracao CHECK (duracao_minutos BETWEEN 5 AND 240)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------
-- clientes: identificados pelo telefone (RN06 - telefone único)
-- tentativas_codigo / codigo_bloqueado_ate: em "Meus agendamentos",
--   5 códigos errados seguidos para o mesmo telefone bloqueiam a busca
--   por 15 minutos (RN40); acertar zera a contagem
-- ----------------------------------------------------------
CREATE TABLE clientes (
    id         INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome       VARCHAR(100) NOT NULL,
    telefone   VARCHAR(11)  NULL,          -- opcional só no atendimento de balcão (RN33)
    tentativas_codigo    TINYINT UNSIGNED NOT NULL DEFAULT 0,
    codigo_bloqueado_ate DATETIME NULL,
    criado_em  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_clientes_telefone UNIQUE (telefone)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------
-- horarios_trabalho: expediente de cada barbeiro (RN03)
-- dia_semana: 1 = segunda ... 7 = domingo
-- ----------------------------------------------------------
CREATE TABLE horarios_trabalho (
    id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    barbeiro_id  INT UNSIGNED NOT NULL,
    dia_semana   TINYINT UNSIGNED NOT NULL,
    hora_inicio  TIME NOT NULL,
    hora_fim     TIME NOT NULL,
    ativo        TINYINT(1) NOT NULL DEFAULT 1,
    CONSTRAINT fk_horarios_barbeiro FOREIGN KEY (barbeiro_id)
        REFERENCES barbeiros (id) ON DELETE RESTRICT,
    CONSTRAINT ck_horarios_dia     CHECK (dia_semana BETWEEN 1 AND 7),
    CONSTRAINT ck_horarios_periodo CHECK (hora_fim > hora_inicio),
    INDEX idx_horarios_barbeiro_dia (barbeiro_id, dia_semana)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------
-- bloqueios_agenda: folgas, feriados, compromissos etc. (RN05, RN21)
-- barbeiro_id NULL = bloqueio da barbearia inteira (só o ADMIN cria)
-- ----------------------------------------------------------
CREATE TABLE bloqueios_agenda (
    id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    barbeiro_id  INT UNSIGNED NULL,
    inicio       DATETIME NOT NULL,
    fim          DATETIME NOT NULL,
    motivo       VARCHAR(150) NOT NULL,
    CONSTRAINT fk_bloqueios_barbeiro FOREIGN KEY (barbeiro_id)
        REFERENCES barbeiros (id) ON DELETE RESTRICT,
    CONSTRAINT ck_bloqueios_periodo CHECK (fim > inicio),
    INDEX idx_bloqueios_periodo (inicio, fim)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------
-- agendamentos: um atendimento de um cliente com um barbeiro
-- RN10: status AGENDADO -> CONFIRMADO -> CONCLUIDO, ou CANCELADO
-- forma_pagamento: como o cliente vai pagar na barbearia (RF18, RN31).
--   NULL só em agendamentos antigos, de antes da versão 5 ("Não informado").
-- token_cancelamento: chave secreta do link /cancelar/<token> (RF21, RN39)
-- codigo_cliente: código curto (4 caracteres) mostrado ao cliente para
--   achar o agendamento em outro celular, junto com o telefone (RN40)
-- cancelado_por / cancelado_em: quem cancelou (barbearia ou cliente) e quando
-- ----------------------------------------------------------
CREATE TABLE agendamentos (
    id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    cliente_id   INT UNSIGNED NOT NULL,
    barbeiro_id  INT UNSIGNED NOT NULL,
    inicio       DATETIME NOT NULL,
    fim          DATETIME NOT NULL,
    status       ENUM('AGENDADO', 'CONFIRMADO', 'CANCELADO', 'CONCLUIDO')
                 NOT NULL DEFAULT 'AGENDADO',
    forma_pagamento ENUM('PIX', 'DINHEIRO', 'DEBITO', 'CREDITO') NULL,
    origem       ENUM('SITE', 'BALCAO') NOT NULL DEFAULT 'SITE',   -- RF19: SITE = agendado pelo cliente, BALCAO = registrado no painel
    motivo_cancelamento VARCHAR(150) NULL,                         -- RN35: obrigatório ao cancelar
    token_cancelamento  VARCHAR(64) NULL,
    codigo_cliente      CHAR(4) NULL,
    cancelado_por       ENUM('BARBEARIA', 'CLIENTE') NULL,
    cancelado_em        DATETIME NULL,
    criado_em    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_agendamentos_token UNIQUE (token_cancelamento),
    CONSTRAINT fk_agendamentos_cliente FOREIGN KEY (cliente_id)
        REFERENCES clientes (id) ON DELETE RESTRICT,
    CONSTRAINT fk_agendamentos_barbeiro FOREIGN KEY (barbeiro_id)
        REFERENCES barbeiros (id) ON DELETE RESTRICT,
    CONSTRAINT ck_agendamentos_periodo CHECK (fim > inicio),
    INDEX idx_agendamentos_barbeiro_inicio (barbeiro_id, inicio),
    INDEX idx_agendamentos_cliente_inicio (cliente_id, inicio),
    INDEX idx_agendamentos_inicio (inicio)   -- agenda da barbearia e relatório (RF16, RF17)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------
-- agendamento_servicos: serviços de cada agendamento (N:N)
-- RN11: guarda preço e duração do momento do agendamento
-- ----------------------------------------------------------
CREATE TABLE agendamento_servicos (
    agendamento_id   INT UNSIGNED NOT NULL,
    servico_id       INT UNSIGNED NOT NULL,
    preco_centavos   INT UNSIGNED NOT NULL,
    duracao_minutos  SMALLINT UNSIGNED NOT NULL,
    PRIMARY KEY (agendamento_id, servico_id),
    CONSTRAINT fk_ags_agendamento FOREIGN KEY (agendamento_id)
        REFERENCES agendamentos (id) ON DELETE CASCADE,
    CONSTRAINT fk_ags_servico FOREIGN KEY (servico_id)
        REFERENCES servicos (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------
-- sessoes: logins abertos no painel (RN25, RN26)
-- token_hash: SHA-256 do token; o token em si só a tela conhece
-- A linha é apagada no "Sair", ao expirar e ao inativar o barbeiro.
-- ----------------------------------------------------------
CREATE TABLE sessoes (
    id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    barbeiro_id  INT UNSIGNED NOT NULL,
    token_hash   CHAR(64)     NOT NULL,
    criada_em    DATETIME     NOT NULL,
    ultimo_uso   DATETIME     NOT NULL,
    CONSTRAINT uq_sessoes_token UNIQUE (token_hash),
    CONSTRAINT fk_sessoes_barbeiro FOREIGN KEY (barbeiro_id)
        REFERENCES barbeiros (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
