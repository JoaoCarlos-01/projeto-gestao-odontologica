USE clinica_terapeutica;

DROP VIEW IF EXISTS vw_sessoes_completas;
DROP VIEW IF EXISTS vw_desempenho_terapeutas;
DROP VIEW IF EXISTS vw_resumo_mensal;

DROP TRIGGER IF EXISTS trg_impedir_cancelamento_realizada;
DROP TRIGGER IF EXISTS trg_log_sessao_deletada;
DROP TRIGGER IF EXISTS trg_log_troca_convenio;

RENAME TABLE
    terapeutas TO dentistas,
    sessoes TO atendimentos,
    log_sessoes_deletadas TO log_atendimentos_deletados;

ALTER TABLE atendimentos
    DROP FOREIGN KEY fk_sessoes_terapeuta,
    CHANGE COLUMN terapeuta_id dentista_id INT UNSIGNED NOT NULL,
    ADD CONSTRAINT fk_atendimentos_dentista
        FOREIGN KEY (dentista_id) REFERENCES dentistas (id)
        ON UPDATE CASCADE ON DELETE RESTRICT;

ALTER TABLE atendimentos
    DROP CHECK ck_sessoes_status,
    MODIFY status VARCHAR(20) NOT NULL DEFAULT 'agendado',
    ADD CONSTRAINT ck_atendimentos_status
        CHECK (status IN ('agendado', 'realizado', 'cancelado'));

UPDATE atendimentos
SET status = CASE status
    WHEN 'agendada' THEN 'agendado'
    WHEN 'realizada' THEN 'realizado'
    WHEN 'cancelada' THEN 'cancelado'
    ELSE status
END;

ALTER TABLE log_atendimentos_deletados
    CHANGE COLUMN sessao_id atendimento_id INT UNSIGNED NOT NULL,
    CHANGE COLUMN terapeuta_id dentista_id INT UNSIGNED NOT NULL;
