USE clinica_odontologica;

DROP TRIGGER IF EXISTS trg_impedir_cancelamento_realizado;
DELIMITER //
CREATE TRIGGER trg_impedir_cancelamento_realizado
BEFORE UPDATE ON atendimentos
FOR EACH ROW
BEGIN
    IF OLD.status = 'realizado' AND NEW.status = 'cancelado' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Não é possível cancelar um atendimento já realizado.';
    END IF;
END//
DELIMITER ;

DROP TRIGGER IF EXISTS trg_log_atendimento_deletado;
DELIMITER //
CREATE TRIGGER trg_log_atendimento_deletado
AFTER DELETE ON atendimentos
FOR EACH ROW
BEGIN
    INSERT INTO log_atendimentos_deletados
        (atendimento_id, paciente_id, dentista_id, data_hora, valor, status, data_exclusao)
    VALUES
        (OLD.id, OLD.paciente_id, OLD.dentista_id, OLD.data_hora, OLD.valor, OLD.status, NOW());
END//
DELIMITER ;

DROP TRIGGER IF EXISTS trg_log_troca_convenio;
DELIMITER //
CREATE TRIGGER trg_log_troca_convenio
AFTER UPDATE ON pacientes
FOR EACH ROW
BEGIN
    IF NOT (OLD.convenio_id <=> NEW.convenio_id) THEN
        INSERT INTO log_trocas_convenio
            (paciente_id, convenio_anterior, convenio_novo, data_troca)
        VALUES
            (OLD.id, OLD.convenio_id, NEW.convenio_id, NOW());
    END IF;
END//
DELIMITER ;
