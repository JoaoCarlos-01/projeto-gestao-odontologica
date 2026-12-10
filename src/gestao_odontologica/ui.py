"""Interface Streamlit da aplicação."""

from collections.abc import Callable
from io import BytesIO

import pandas as pd
import streamlit as st
from sqlalchemy.engine import Engine

from .config import DatabaseConfig
from .database import create_database_engine, table_columns
from .repositories import Repository
from .validation import normalize_name, validate_future_datetime, validate_name, validate_positive_amount


ALLOWED_TABLES = {
    "pacientes",
    "dentistas",
    "salas",
    "convenios",
    "atendimentos",
    "vw_desempenho_dentistas",
    "vw_resumo_mensal",
    "vw_atendimentos_completos",
}


def _error(error: Exception) -> None:
    st.error(f"Não foi possível realizar a operação: {error}")


def _handle(action: Callable[[], None], success_message: str) -> None:
    try:
        action()
        st.success(success_message)
    except ValueError as error:
        st.warning(str(error))
    except Exception as error:
        _error(error)


def _export(dataframe: pd.DataFrame, name: str) -> None:
    left, right = st.columns(2)
    with left:
        st.download_button(
            "📥 Exportar CSV",
            data=dataframe.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"{name}.csv",
            mime="text/csv",
            key=f"{name}_csv",
        )
    with right:
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            dataframe.to_excel(writer, index=False, sheet_name="Relatorio")
        buffer.seek(0)
        st.download_button(
            "📥 Exportar Excel",
            data=buffer,
            file_name=f"{name}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"{name}_xlsx",
        )


def _connection_sidebar() -> Engine | None:
    defaults = DatabaseConfig.from_environment()
    with st.sidebar:
        st.header("🔌 Conexão com MySQL")
        username = st.text_input("Usuário", value=defaults.username)
        password = st.text_input("Senha MySQL", type="password")
        host = st.text_input("Servidor", value=defaults.host)
        port = st.text_input("Porta", value=str(defaults.port))
        database = st.text_input("Banco de dados", value=defaults.database)
        connect = st.button("Conectar ao banco", use_container_width=True)

    if "engine" not in st.session_state:
        st.session_state.engine = None

    if connect:
        try:
            port_number = int(port)
            if not 1 <= port_number <= 65535:
                raise ValueError("A porta deve estar entre 1 e 65535.")
            config = DatabaseConfig(username, password, host, port_number, database)
            st.session_state.engine = create_database_engine(config)
            st.success("Conexão realizada com sucesso!")
        except ValueError as error:
            st.warning(str(error))
        except Exception as error:
            st.error("Não foi possível conectar ao MySQL. Verifique os dados informados.")
            st.caption(str(error))
    return st.session_state.engine


def _simple_management(repository: Repository, table: str, title: str, icon: str) -> None:
    st.header(f"{icon} Gerenciamento de {title}")
    create_tab, edit_tab, delete_tab = st.tabs(["Cadastrar", "Consultar e editar", "Excluir"])

    with create_tab:
        with st.form(f"create_{table}"):
            name = st.text_input(f"Nome do {title.rstrip('s')}")
            if st.form_submit_button(f"Cadastrar {title.rstrip('s')}"):
                _handle(
                    lambda: repository.create_simple(table, validate_name(name)),
                    f"{title.capitalize()} cadastrado!",
                )

    with edit_tab:
        dataframe = repository.list_simple(table)
        st.dataframe(dataframe, use_container_width=True)
        if not dataframe.empty:
            record_id = st.selectbox("Selecione o registro", dataframe["id"].tolist(), key=f"edit_{table}")
            record = dataframe[dataframe["id"] == record_id].iloc[0]
            with st.form(f"edit_form_{table}"):
                new_name = st.text_input("Nome", value=record["nome"])
                if st.form_submit_button("Salvar alterações"):
                    _handle(
                        lambda: repository.update_simple(table, int(record_id), validate_name(new_name)),
                        f"{title.capitalize()} atualizado!",
                    )

    with delete_tab:
        dataframe = repository.list_simple(table)
        st.dataframe(dataframe, use_container_width=True)
        if not dataframe.empty:
            record_id = st.selectbox(
                "Selecione o registro para excluir",
                dataframe["id"].tolist(),
                key=f"delete_{table}",
            )
            if st.button(f"Excluir {title.rstrip('s')}"):
                _handle(
                    lambda: repository.delete_simple(table, int(record_id)),
                    f"{title.capitalize()} excluído!",
                )


def _dashboard(repository: Repository) -> None:
    st.header("📊 Dashboard")
    counts = repository.dashboard_counts()
    columns = st.columns(4)
    labels = (
        ("Pacientes", "pacientes"),
        ("Dentistas", "dentistas"),
        ("Atendimentos", "atendimentos"),
        ("Salas", "salas"),
    )
    for column, (label, table) in zip(columns, labels):
        column.metric(label, counts[table])
    st.subheader("Últimos atendimentos")
    st.dataframe(repository.latest_appointments(), use_container_width=True)


def _patients(repository: Repository) -> None:
    st.header("👥 Gerenciamento de pacientes")
    create_tab, edit_tab, delete_tab = st.tabs(["Cadastrar", "Consultar e editar", "Excluir"])
    with create_tab:
        insurance_options = repository.options("convenios")
        with st.form("create_patient"):
            name = st.text_input("Nome do paciente")
            insurance = st.selectbox("Convênio", ["Sem convênio", *insurance_options])
            if st.form_submit_button("Cadastrar paciente"):
                insurance_id = None if insurance == "Sem convênio" else insurance_options[insurance]
                _handle(
                    lambda: repository.create_patient(validate_name(name), insurance_id),
                    "Paciente cadastrado!",
                )

    with edit_tab:
        dataframe = repository.patients()
        st.dataframe(dataframe, use_container_width=True)
        if not dataframe.empty:
            record_id = st.selectbox("ID do paciente", dataframe["id"].tolist(), key="edit_patient")
            record = dataframe[dataframe["id"] == record_id].iloc[0]
            insurance_options = repository.options("convenios")
            insurance_labels = ["Sem convênio", *insurance_options]
            current = "Sem convênio"
            if pd.notna(record["convenio_id"]):
                current = next(
                    (label for label, id_ in insurance_options.items() if id_ == int(record["convenio_id"])),
                    "Sem convênio",
                )
            with st.form("edit_patient_form"):
                new_name = st.text_input("Nome", value=record["nome"])
                insurance = st.selectbox("Convênio", insurance_labels, index=insurance_labels.index(current))
                if st.form_submit_button("Salvar alterações"):
                    insurance_id = None if insurance == "Sem convênio" else insurance_options[insurance]
                    _handle(
                        lambda: repository.update_patient(int(record_id), validate_name(new_name), insurance_id),
                        "Paciente atualizado!",
                    )

    with delete_tab:
        dataframe = repository.list_simple("pacientes")
        st.dataframe(dataframe, use_container_width=True)
        if not dataframe.empty:
            record_id = st.selectbox("Selecione o paciente", dataframe["id"].tolist(), key="delete_patient")
            if st.button("Excluir paciente"):
                _handle(
                    lambda: repository.delete_simple("pacientes", int(record_id)),
                    "Paciente excluído!",
                )


def _appointments(repository: Repository) -> None:
    st.header("📅 Gerenciamento de atendimentos")
    create_tab, edit_tab, cancel_tab = st.tabs(
        ["Agendar atendimento", "Consultar e editar", "Cancelar atendimento"]
    )
    with create_tab:
        patients = repository.options("pacientes")
        dentists = repository.options("dentistas")
        rooms = repository.options("salas")
        if not patients or not dentists or not rooms:
            st.warning("Cadastre pacientes, dentistas e salas antes de agendar.")
        else:
            with st.form("create_appointment"):
                patient = st.selectbox("Paciente", list(patients))
                dentist = st.selectbox("Dentista", list(dentists))
                room = st.selectbox("Sala", list(rooms))
                appointment_date = st.date_input("Data do atendimento")
                appointment_time = st.time_input("Horário")
                value = st.number_input("Valor", min_value=0.0, step=10.0)
                if st.form_submit_button("Agendar atendimento"):
                    _handle(
                        lambda: repository.create_appointment(
                            patients[patient],
                            dentists[dentist],
                            rooms[room],
                            validate_future_datetime(appointment_date, appointment_time),
                            validate_positive_amount(value),
                        ),
                        "Atendimento agendado!",
                    )

    with edit_tab:
        dataframe = repository.appointments()
        st.dataframe(dataframe, use_container_width=True)
        if not dataframe.empty:
            record_id = st.selectbox(
                "Selecione o atendimento",
                dataframe["id"].tolist(),
                key="edit_appointment",
            )
            record = dataframe[dataframe["id"] == record_id].iloc[0]
            statuses = ["agendado", "realizado", "cancelado"]
            if record["status"] not in statuses:
                statuses.append(record["status"])
            with st.form("edit_appointment_form"):
                status = st.selectbox("Status", statuses, index=statuses.index(record["status"]))
                value = st.number_input("Valor", min_value=0.0, value=float(record["valor"]))
                if st.form_submit_button("Atualizar atendimento"):
                    _handle(
                        lambda: repository.update_appointment(
                            int(record_id),
                            status,
                            validate_positive_amount(value),
                        ),
                        "Atendimento atualizado!",
                    )

    with cancel_tab:
        dataframe = repository.appointments()[["id", "data_hora", "status"]]
        st.dataframe(dataframe, use_container_width=True)
        if not dataframe.empty:
            record_id = st.selectbox(
                "Selecione o atendimento",
                dataframe["id"].tolist(),
                key="cancel_appointment",
            )
            if st.button("Cancelar atendimento"):
                _handle(
                    lambda: repository.cancel_appointment(int(record_id)),
                    "Atendimento cancelado!",
                )


def _custom_report(engine: Engine, repository: Repository) -> None:
    st.header("📊 Criador de Relatórios Personalizados")
    table = st.selectbox("Escolha a tabela ou View", sorted(ALLOWED_TABLES))
    columns = table_columns(engine, table)
    if not columns:
        st.warning("Não foram encontradas colunas nessa tabela ou View.")
        return
    selected_columns = st.multiselect("Campos para visualizar", columns, default=columns)
    use_filter = st.checkbox("Aplicar filtro")
    filter_column = None
    filter_value = ""
    if use_filter:
        filter_column = st.selectbox("Campo do filtro", columns)
        filter_value = st.text_input("Valor ou parte do valor")
    if st.button("🔍 Gerar relatório", type="primary"):
        if not selected_columns:
            st.warning("Selecione pelo menos um campo.")
            return
        dataframe = repository.report(table, selected_columns, filter_column, normalize_name(filter_value))
        st.success(f"Relatório gerado: {len(dataframe)} registro(s).")
        st.dataframe(dataframe, use_container_width=True)
        if not dataframe.empty:
            _export(dataframe, f"relatorio_{table}")


def _reports(repository: Repository) -> None:
    st.header("📈 Relatórios e consultas")
    reports = {
        "Desempenho dos dentistas": "vw_desempenho_dentistas",
        "Resumo mensal": "vw_resumo_mensal",
        "Atendimentos completos": "vw_atendimentos_completos",
    }
    for title, view in reports.items():
        with st.expander(title):
            try:
                dataframe = repository.report_view(view)
                st.dataframe(dataframe, use_container_width=True)
                _export(dataframe, view)
            except Exception as error:
                st.warning(f"Não foi possível consultar esta View: {error}")
    st.divider()
    st.subheader("Consulta geral de atendimentos")
    dataframe = repository.appointments()
    st.dataframe(dataframe, use_container_width=True)
    _export(dataframe, "atendimentos_odontologicos")


def render_app() -> None:
    st.title("🦷 Sistema de Gestão Odontológica")
    st.caption("Gerenciamento de pacientes, dentistas e atendimentos")
    engine = _connection_sidebar()
    if engine is None:
        st.info("Informe os dados do MySQL na barra lateral e clique em Conectar ao banco.")
        st.stop()

    repository = Repository(engine)
    menu = st.sidebar.radio(
        "MENU PRINCIPAL",
        [
            "Dashboard",
            "Pacientes",
            "Dentistas",
            "Salas",
            "Convênios",
            "Atendimentos",
            "Relatório Personalizado",
            "Relatórios",
        ],
    )

    if menu == "Dashboard":
        _dashboard(repository)
    elif menu == "Pacientes":
        _patients(repository)
    elif menu == "Dentistas":
        _simple_management(repository, "dentistas", "dentistas", "🦷")
    elif menu == "Salas":
        _simple_management(repository, "salas", "salas", "🚪")
    elif menu == "Convênios":
        _simple_management(repository, "convenios", "convênios", "📋")
    elif menu == "Atendimentos":
        _appointments(repository)
    elif menu == "Relatório Personalizado":
        _custom_report(engine, repository)
    elif menu == "Relatórios":
        _reports(repository)

    st.sidebar.divider()
    st.sidebar.caption("Sistema de Gestão Odontológica")
    st.sidebar.caption("Python + Streamlit + MySQL")
