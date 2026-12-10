USE clinica_odontologica;

CREATE OR REPLACE VIEW vw_atendimentos_completos AS
SELECT a.id AS id_atendimento, p.nome AS paciente, d.nome AS dentista,
       sa.nome AS sala, c.nome AS convenio, a.data_hora, a.valor, a.status
FROM atendimentos a
JOIN pacientes p ON p.id = a.paciente_id
JOIN dentistas d ON d.id = a.dentista_id
JOIN salas sa ON sa.id = a.sala_id
LEFT JOIN convenios c ON c.id = p.convenio_id;

CREATE OR REPLACE VIEW vw_desempenho_dentistas AS
SELECT d.id, d.nome AS dentista, COUNT(a.id) AS total_atendimentos
FROM dentistas d
LEFT JOIN atendimentos a ON a.dentista_id = d.id
GROUP BY d.id, d.nome;

CREATE OR REPLACE VIEW vw_resumo_mensal AS
SELECT YEAR(data_hora) AS ano, MONTH(data_hora) AS mes,
       COUNT(*) AS total_atendimentos, SUM(valor) AS valor_total
FROM atendimentos
GROUP BY YEAR(data_hora), MONTH(data_hora);
