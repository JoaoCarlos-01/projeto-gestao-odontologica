CREATE DATABASE IF NOT EXISTS clinica_odontologica
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE clinica_odontologica;

CREATE TABLE IF NOT EXISTS convenios (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    UNIQUE KEY uq_convenios_nome (nome)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pacientes (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    convenio_id INT UNSIGNED NULL,
    CONSTRAINT fk_pacientes_convenio
        FOREIGN KEY (convenio_id) REFERENCES convenios (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX ix_pacientes_nome (nome)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dentistas (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    UNIQUE KEY uq_dentistas_nome (nome)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS salas (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(50) NOT NULL,
    UNIQUE KEY uq_salas_nome (nome)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS atendimentos (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    paciente_id INT UNSIGNED NOT NULL,
    dentista_id INT UNSIGNED NOT NULL,
    sala_id INT UNSIGNED NOT NULL,
    data_hora DATETIME NOT NULL,
    valor DECIMAL(10,2) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'agendado',
    CONSTRAINT ck_atendimentos_valor CHECK (valor > 0),
    CONSTRAINT ck_atendimentos_status CHECK (status IN ('agendado', 'realizado', 'cancelado')),
    CONSTRAINT fk_atendimentos_paciente
        FOREIGN KEY (paciente_id) REFERENCES pacientes (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_atendimentos_dentista
        FOREIGN KEY (dentista_id) REFERENCES dentistas (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_atendimentos_sala
        FOREIGN KEY (sala_id) REFERENCES salas (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX ix_atendimentos_data_hora (data_hora),
    INDEX ix_atendimentos_status (status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS log_atendimentos_deletados (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    atendimento_id INT UNSIGNED NOT NULL,
    paciente_id INT UNSIGNED NOT NULL,
    dentista_id INT UNSIGNED NOT NULL,
    data_hora DATETIME NOT NULL,
    valor DECIMAL(10,2) NOT NULL,
    status VARCHAR(20) NOT NULL,
    data_exclusao DATETIME NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS log_trocas_convenio (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    paciente_id INT UNSIGNED NOT NULL,
    convenio_anterior INT UNSIGNED NULL,
    convenio_novo INT UNSIGNED NULL,
    data_troca DATETIME NOT NULL
) ENGINE=InnoDB;
