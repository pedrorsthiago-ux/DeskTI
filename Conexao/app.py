from flask import Flask, render_template, request, session, redirect, flash
from flask_wtf.csrf import CSRFProtect
from conexao import conectar_banco
from werkzeug.security import check_password_hash
from dotenv import load_dotenv
from datetime import datetime
import os

# CARREGAR VARIAVEIS DO ARQUIVO .ENV

load_dotenv(
    dotenv_path=os.path.join(os.path.dirname(__file__), ".env"),
    override=True
)

pasta_projeto = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

app = Flask(
    __name__,
    template_folder=pasta_projeto,
    static_folder=pasta_projeto,
    static_url_path="/arquivos"
)

app.secret_key = os.getenv("SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("SECRET_KEY não foi configurada no arquivo .env")

csrf = CSRFProtect(app)

# CONFIGURACOES DE SEGURANCA DA SESSAO

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False

# VERIFICAR SE O USUARIO E ADMINISTRADOR

def usuario_administrador():
    return (
        "usuario_id" in session
        and session.get("tipo_usuario") == "Administrador"
    )

# PAGINA INICIAL - LOGIN

@app.route("/")
def inicio():
    return render_template("FormLogin/fss.html")


# LOGIN

@app.route("/login", methods=["GET"])
def abrir_login():
    return render_template("FormLogin/fss.html")


@app.route("/login", methods=["POST"])
def login():
    try:
        banco = conectar_banco()
        cursor = banco.cursor(dictionary=True)

        email = request.form["email"]
        senha = request.form["senha"]

        sql = "SELECT * FROM usuarios WHERE email = %s"
        cursor.execute(sql, (email,))

        usuario = cursor.fetchone()

        cursor.close()
        banco.close()

        if usuario and check_password_hash(usuario["senha"], senha):
            session.clear()

            session["usuario_id"] = usuario["id"]
            session["nome"] = usuario["nome"]
            session["tipo_usuario"] = usuario["tipo_usuario"]

            return redirect("/painel")

        return "E-mail ou senha incorretos!"

    except Exception as erro:
        print(f"Erro ao realizar login: {erro}")
        return "Não foi possível realizar o login. Tente novamente.", 500

# PAINEL PRINCIPAL

@app.route("/painel", methods=["GET"])
def painel():
    if "usuario_id" not in session:
        return redirect("/")

    return render_template(
        "Painel/painel.html",
        nome=session.get("nome"),
        tipo_usuario=session.get("tipo_usuario")
    )

# SAIR DA CONTA

@app.route("/sair", methods=["POST"])
def sair():
    session.clear()
    return redirect("/")

# FORMULARIO DE EQUIPAMENTOS

@app.route("/equipamentos", methods=["GET"])
def abrir_equipamentos():
    if "usuario_id" not in session:
        return redirect("/")

    return render_template("src/FormEquipamentos/fe.html")



# SALVAR SOLICITACAO DE EQUIPAMENTOS

@app.route("/salvar-solicitacao", methods=["POST"])
def salvar_solicitacao():
    try:
        if "usuario_id" not in session:
            return redirect("/")

        # RECEBER E TRATAR OS DADOS

        tipo = request.form.get("tipo", "").strip()
        equipamento = request.form.get("equipamento", "").strip()
        descricao = request.form.get("descricao", "").strip()

        # VALIDAR O TIPO DE SOLICITACAO

        tipos_permitidos = [
            "Reserva de equipamentos",
            "Relatar problema com equipamento"
        ]

        if tipo not in tipos_permitidos:
            return "Tipo de solicitação inválido!", 400

        # VALIDAR OS CAMPOS OBRIGATORIOS

        if not equipamento or not descricao:
            return "Preencha todos os campos obrigatórios!", 400

        # CONECTAR AO BANCO

        banco = conectar_banco()
        cursor = banco.cursor()

        sql = """
            INSERT INTO solicitacoes
            (usuario_id, tipo, equipamento, descricao, status)
            VALUES (%s, %s, %s, %s, %s)
        """

        valores = (
            session["usuario_id"],
            tipo,
            equipamento,
            descricao,
            "Pendente"
        )

        cursor.execute(sql, valores)
        banco.commit()

        cursor.close()
        banco.close()

        flash("Solicitação cadastrada com sucesso!", "sucesso")
        return redirect("/equipamentos")

    except Exception as erro:
        print(f"Erro ao salvar solicitação: {erro}")
        return "Não foi possível salvar a solicitação. Tente novamente.", 500

# CONSULTAR TODAS AS SOLICITACOES - ADMINISTRADOR

@app.route("/admin/solicitacoes", methods=["GET"])
def admin_solicitacoes():
    if "usuario_id" not in session:
        return redirect("/")

    if not usuario_administrador():
        return "Acesso não autorizado!", 403

    try:
        banco = conectar_banco()
        cursor = banco.cursor(dictionary=True)

        sql = """
            SELECT
                s.id,
                u.nome AS solicitante,
                s.tipo,
                s.equipamento,
                s.descricao,
                s.status
            FROM solicitacoes s
            INNER JOIN usuarios u
                ON s.usuario_id = u.id
            ORDER BY s.id DESC
        """

        cursor.execute(sql)
        solicitacoes = cursor.fetchall()

        cursor.close()
        banco.close()

        return render_template(
            "src/FormEquipamentos/consulta.html",
            solicitacoes=solicitacoes,
            admin=True
        )
    
    except Exception as erro:
        print(f"Erro ao consultar todas as solicitações: {erro}")
        return "Não foi possível consultar as solicitações.", 500


# CONSULTAR SOLICITACOES DO USUARIO

@app.route("/minhas-solicitacoes", methods=["GET"])
def minhas_solicitacoes():
    try:
        if "usuario_id" not in session:
            return redirect("/")

        banco = conectar_banco()
        cursor = banco.cursor(dictionary=True)

        sql = """
            SELECT
                s.id,
                u.nome AS solicitante,
                s.tipo,
                s.equipamento,
                s.descricao,
                s.status
            FROM solicitacoes s
            INNER JOIN usuarios u
                ON s.usuario_id = u.id
            WHERE s.usuario_id = %s
            ORDER BY s.id DESC
        """

        cursor.execute(sql, (session["usuario_id"],))
        solicitacoes = cursor.fetchall()

        cursor.close()
        banco.close()

        return render_template(
            "src/FormEquipamentos/consulta.html",
            solicitacoes=solicitacoes,
            admin=False
        )

    except Exception as erro:
        print(f"Erro ao consultar solicitações: {erro}")
        return "Não foi possível consultar as solicitações. Tente novamente.", 500


# ABRIR PAGINA DE EDICAO

@app.route("/editar-solicitacao/<int:id>", methods=["GET"])
def abrir_edicao_solicitacao(id):
    try:
        if "usuario_id" not in session:
            return redirect("/")

        banco = conectar_banco()
        cursor = banco.cursor(dictionary=True)

        sql = """
            SELECT id, tipo, equipamento, descricao, status
            FROM solicitacoes
            WHERE id = %s AND usuario_id = %s
        """

        cursor.execute(sql, (id, session["usuario_id"]))
        solicitacao = cursor.fetchone()

        cursor.close()
        banco.close()

        if not solicitacao:
            return "Solicitação não encontrada ou acesso não autorizado!", 404

        return render_template(
            "src/FormEquipamentos/editar.html",
            solicitacao=solicitacao
        )

    except Exception as erro:
        print(f"Erro ao abrir edição da solicitação: {erro}")
        return "Não foi possível abrir a edição. Tente novamente.", 500



# SALVAR EDICAO DA SOLICITACAO

@app.route("/editar-solicitacao/<int:id>", methods=["POST"])
def salvar_edicao_solicitacao(id):
    try:
        if "usuario_id" not in session:
            return redirect("/")

        banco = conectar_banco()
        cursor = banco.cursor(dictionary=True)

        # Verificar se a solicitação pertence ao usuário
        cursor.execute(
            "SELECT * FROM solicitacoes WHERE id = %s AND usuario_id = %s",
            (id, session["usuario_id"])
        )

        solicitacao = cursor.fetchone()

        cursor.close()

        if not solicitacao:
            banco.close()
            return "Solicitação não encontrada ou acesso não autorizado!", 404

        # Receber os dados
        tipo = request.form.get("tipo", "").strip()
        equipamento = request.form.get("equipamento", "").strip()
        descricao = request.form.get("descricao", "").strip()
        status = request.form.get("status", "").strip()

        # Preservar os dados digitados
        solicitacao.update({
            "tipo": tipo,
            "equipamento": equipamento,
            "descricao": descricao,
            "status": status
        })

        # Exibir erro dentro do formulário
        def mostrar_erro(mensagem):
            flash(mensagem)
            return render_template(
                "src/FormEquipamentos/editar.html",
                solicitacao=solicitacao
            ), 400

        # Validar campos obrigatórios
        if not all([tipo, equipamento, descricao, status]):
            banco.close()
            return mostrar_erro("Preencha todos os campos obrigatórios!")

        # Validar tipo de solicitação
        tipos_permitidos = [
            "Reserva de equipamentos",
            "Relatar problema com equipamento"
        ]

        if tipo not in tipos_permitidos:
            banco.close()
            return mostrar_erro("Tipo de solicitação inválido!")

        # Validar status
        status_permitidos = [
            "Pendente",
            "Em andamento",
            "Concluído"
        ]

        if status not in status_permitidos:
            banco.close()
            return mostrar_erro("Status inválido!")

        # Atualizar banco de dados
        cursor = banco.cursor()

        sql = """
            UPDATE solicitacoes
            SET tipo = %s,
                equipamento = %s,
                descricao = %s,
                status = %s
            WHERE id = %s AND usuario_id = %s
        """

        valores = (
            tipo,
            equipamento,
            descricao,
            status,
            id,
            session["usuario_id"]
        )

        cursor.execute(sql, valores)
        banco.commit()

        cursor.close()
        banco.close()

        return redirect("/minhas-solicitacoes")

    except Exception as erro:
        print(f"Erro ao atualizar solicitação: {erro}")
        return "Não foi possível atualizar a solicitação. Tente novamente.", 500

# EXCLUIR SOLICITACAO

@app.route("/excluir-solicitacao/<int:id>", methods=["POST"])
def excluir_solicitacao(id):
    try:
        if "usuario_id" not in session:
            return redirect("/")

        banco = conectar_banco()
        cursor = banco.cursor()

        sql = """
            DELETE FROM solicitacoes
            WHERE id = %s AND usuario_id = %s
        """

        cursor.execute(sql, (id, session["usuario_id"]))
        banco.commit()

        excluida = cursor.rowcount

        cursor.close()
        banco.close()

        if excluida == 0:
            return "Solicitação não encontrada ou acesso não autorizado!", 404

        return redirect("/minhas-solicitacoes")

    except Exception as erro:
        print(f"Erro ao excluir solicitação: {erro}")
        return "Não foi possível excluir a solicitação. Tente novamente.", 500


# CONSULTAR TODOS OS AGENDAMENTOS - ADMINISTRADOR

@app.route("/admin/agendamentos", methods=["GET"])
def admin_agendamentos():
    if "usuario_id" not in session:
        return redirect("/")

    if not usuario_administrador():
        return "Acesso não autorizado!", 403

    try:
        banco = conectar_banco()
        cursor = banco.cursor(dictionary=True)

        sql = """
            SELECT
                a.*,
                u.nome AS solicitante
            FROM agendamentos a
            INNER JOIN usuarios u
                ON a.usuario_id = u.id
            ORDER BY a.id DESC
        """

        cursor.execute(sql)
        agendamentos = cursor.fetchall()

        cursor.close()
        banco.close()

        return render_template(
            "FormAgendamento/consulta_agendamentos.html",
            agendamentos=agendamentos,
            admin=True
        )

    except Exception as erro:
        print(f"Erro ao consultar todos os agendamentos: {erro}")
        return "Não foi possível consultar os agendamentos.", 500


# EDITAR SOLICITACAO - ADMINISTRADOR (ABRIR FORMULARIO)

@app.route("/admin/editar-solicitacao/<int:id>", methods=["GET"])
def admin_editar_solicitacao(id):

    if "usuario_id" not in session:
        return redirect("/")

    if not usuario_administrador():
        return "Acesso não autorizado!", 403

    banco = None
    cursor = None

    try:
        banco = conectar_banco()
        cursor = banco.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, tipo, equipamento, descricao, status
            FROM solicitacoes
            WHERE id = %s
            """,
            (id,)
        )

        solicitacao = cursor.fetchone()

        if not solicitacao:
            return "Solicitação não encontrada!", 404

        return render_template(
            "src/FormEquipamentos/editar.html",
            solicitacao=solicitacao,
            admin=True
        )

    except Exception as erro:
        print(f"Erro ao abrir edição administrativa: {erro}")
        return "Não foi possível abrir a edição.", 500

    finally:
        if cursor:
            cursor.close()

        if banco:
            banco.close()

# EDITAR SOLICITACAO - ADMINISTRADOR (SALVAR)

@app.route("/admin/editar-solicitacao/<int:id>", methods=["POST"])
def admin_salvar_solicitacao(id):

    if "usuario_id" not in session:
        return redirect("/")

    if not usuario_administrador():
        return "Acesso não autorizado!", 403

    tipo = request.form.get("tipo", "").strip()
    equipamento = request.form.get("equipamento", "").strip()
    descricao = request.form.get("descricao", "").strip()
    status = request.form.get("status", "").strip()

    tipos_validos = [
        "Reserva de equipamentos",
        "Relatar problema com equipamento"
    ]

    status_validos = [
        "Pendente",
        "Em andamento",
        "Concluído"
    ]

    if (
        tipo not in tipos_validos
        or not equipamento
        or not descricao
        or status not in status_validos
    ):
        banco = conectar_banco()
        cursor = banco.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, tipo, equipamento, descricao, status
            FROM solicitacoes
            WHERE id = %s
            """,
            (id,)
        )

        solicitacao = cursor.fetchone()

        cursor.close()
        banco.close()

        if not solicitacao:
            return "Solicitação não encontrada!", 404

        solicitacao["tipo"] = tipo
        solicitacao["equipamento"] = equipamento
        solicitacao["descricao"] = descricao
        solicitacao["status"] = status

        return render_template(
            "src/FormEquipamentos/editar.html",
            solicitacao=solicitacao,
            admin=True,
            erro="Preencha os campos corretamente."
        )

    try:
        banco = conectar_banco()
        cursor = banco.cursor()

        sql = """
            UPDATE solicitacoes
            SET tipo = %s,
                equipamento = %s,
                descricao = %s,
                status = %s
            WHERE id = %s
        """

        cursor.execute(
            sql,
            (tipo, equipamento, descricao, status, id)
        )

        banco.commit()

        cursor.close()
        banco.close()

        return redirect("/admin/solicitacoes")

    except Exception as erro:
        print("Erro ao editar solicitação:", erro)
        return "Erro interno ao editar solicitação.", 500


# EXCLUIR SOLICITACAO - ADMINISTRADOR

@app.route("/admin/excluir-solicitacao/<int:id>", methods=["POST"])
def admin_excluir_solicitacao(id):

    if "usuario_id" not in session:
        return redirect("/")

    if not usuario_administrador():
        return "Acesso não autorizado!", 403

    try:
        banco = conectar_banco()
        cursor = banco.cursor()

        sql = """
            DELETE FROM solicitacoes
            WHERE id = %s
        """

        cursor.execute(sql, (id,))
        banco.commit()

        if cursor.rowcount == 0:
            cursor.close()
            banco.close()
            return "Solicitação não encontrada!", 404

        cursor.close()
        banco.close()

        return redirect("/admin/solicitacoes")

    except Exception as erro:
        print("Erro ao excluir solicitação:", erro)
        return "Erro interno ao excluir solicitação.", 500

# CONSULTAR AGENDAMENTOS

@app.route("/meus-agendamentos", methods=["GET"])
def meus_agendamentos():
    try:
        if "usuario_id" not in session:
            return redirect("/")

        banco = conectar_banco()
        cursor = banco.cursor(dictionary=True)

        sql = """
            SELECT
                id,
                nome,
                email,
                matricula,
                telefone,
                servico,
                data_agendamento,
                horario,
                descricao
            FROM agendamentos
            WHERE usuario_id = %s
        """

        cursor.execute(sql, (session["usuario_id"],))
        agendamentos = cursor.fetchall()

        cursor.close()
        banco.close()

        return render_template(
            "FormAgendamento/consulta_agendamentos.html",
            agendamentos=agendamentos,
            admin=False
        )

    except Exception as erro:
        print(f"Erro ao consultar agendamentos: {erro}")
        return "Não foi possível consultar os agendamentos. Tente novamente.", 500


# ABRIR EDICAO DE AGENDAMENTO - ADMINISTRADOR

@app.route("/admin/editar-agendamento/<int:id>", methods=["GET"])
def admin_abrir_edicao_agendamento(id):

    if "usuario_id" not in session:
        return redirect("/")

    if not usuario_administrador():
        return "Acesso não autorizado!", 403

    try:
        banco = conectar_banco()
        cursor = banco.cursor(dictionary=True)

        sql = """
            SELECT
                id,
                nome,
                email,
                matricula,
                telefone,
                servico,
                data_agendamento,
                horario,
                descricao
            FROM agendamentos
            WHERE id = %s
        """

        cursor.execute(sql, (id,))
        agendamento = cursor.fetchone()

        cursor.close()
        banco.close()

        if not agendamento:
            return "Agendamento não encontrado!", 404

        return render_template(
            "FormAgendamento/editar_agendamento.html",
            agendamento=agendamento,
            admin=True
        )

    except Exception as erro:
        print(f"Erro ao abrir edição do agendamento: {erro}")
        return "Não foi possível abrir a edição.", 500


# SALVAR EDICAO DE AGENDAMENTO - ADMINISTRADOR

@app.route("/admin/editar-agendamento/<int:id>", methods=["POST"])
def admin_salvar_edicao_agendamento(id):

    if "usuario_id" not in session:
        return redirect("/")

    if not usuario_administrador():
        return "Acesso não autorizado!", 403

    banco = None
    cursor = None

    try:
        banco = conectar_banco()
        cursor = banco.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM agendamentos WHERE id = %s",
            (id,)
        )

        agendamento = cursor.fetchone()

        if not agendamento:
            return "Agendamento não encontrado!", 404

        nome = request.form.get("Nome", "").strip()
        email = request.form.get("Email", "").strip()
        matricula = request.form.get("Matricula", "").strip()
        telefone = request.form.get("Telefone", "").strip()
        servico = request.form.get("Servico", "").strip()
        data = request.form.get("Data", "").strip()
        horario = request.form.get("Horario", "").strip()
        descricao = request.form.get("Descricao", "").strip()

        agendamento.update({
            "nome": nome,
            "email": email,
            "matricula": matricula,
            "telefone": telefone,
            "servico": servico,
            "data_agendamento": data,
            "horario": horario,
            "descricao": descricao
        })

        def mostrar_erro(mensagem):
            flash(mensagem)

            return render_template(
                "FormAgendamento/editar_agendamento.html",
                agendamento=agendamento,
                admin=True
            ), 400

        if not all([
            nome, email, matricula, telefone,
            servico, data, horario, descricao
        ]):
            return mostrar_erro("Preencha todos os campos obrigatórios!")

        if len(nome) < 5:
            return mostrar_erro("O nome deve possuir pelo menos 5 caracteres!")

        if "@" not in email or "." not in email.split("@")[-1]:
            return mostrar_erro("Informe um e-mail válido!")

        servicos_permitidos = [
            "manutencao", "internet", "sistemas",
            "instalacao", "outros"
        ]

        if servico not in servicos_permitidos:
            return mostrar_erro("Tipo de atendimento inválido!")

        try:
            datetime.strptime(data, "%Y-%m-%d")
        except ValueError:
            return mostrar_erro("Data inválida!")

        horarios_permitidos = [
            "08:00", "09:00", "10:00",
            "14:00", "15:00", "16:00"
        ]

        if horario not in horarios_permitidos:
            return mostrar_erro("Horário inválido!")

        if len(descricao) > 900:
            return mostrar_erro(
                "A descrição deve ter no máximo 900 caracteres!"
            )

        cursor.execute(
            """
            UPDATE agendamentos
            SET nome = %s,
                email = %s,
                matricula = %s,
                telefone = %s,
                servico = %s,
                data_agendamento = %s,
                horario = %s,
                descricao = %s
            WHERE id = %s
            """,
            (
                nome, email, matricula, telefone,
                servico, data, horario, descricao, id
            )
        )

        banco.commit()

        return redirect("/admin/agendamentos")

    except Exception as erro:
        if banco:
            banco.rollback()

        print(f"Erro ao atualizar agendamento pelo administrador: {erro}")
        return "Não foi possível atualizar o agendamento.", 500

    finally:
        if cursor:
            cursor.close()

        if banco:
            banco.close()

# EXCLUIR AGENDAMENTO

@app.route("/excluir-agendamento/<int:id>", methods=["POST"])
def excluir_agendamento(id):
    try:
        if "usuario_id" not in session:
            return redirect("/")

        banco = conectar_banco()
        cursor = banco.cursor()

        sql = """
            DELETE FROM agendamentos
            WHERE id = %s AND usuario_id = %s
        """

        cursor.execute(sql, (id, session["usuario_id"]))
        banco.commit()

        excluido = cursor.rowcount

        cursor.close()
        banco.close()

        if excluido == 0:
            return "Agendamento não encontrado ou acesso não autorizado!", 404

        return redirect("/meus-agendamentos")

    except Exception as erro:
        print(f"Erro ao excluir agendamento: {erro}")
        return "Não foi possível excluir o agendamento. Tente novamente.", 500

    

# EXCLUIR AGENDAMENTO - ADMINISTRADOR

@app.route("/admin/excluir-agendamento/<int:id>", methods=["POST"])
def admin_excluir_agendamento(id):

    if "usuario_id" not in session:
        return redirect("/")

    if not usuario_administrador():
        return "Acesso não autorizado!", 403

    banco = None
    cursor = None

    try:
        banco = conectar_banco()
        cursor = banco.cursor()

        cursor.execute(
            "SELECT id FROM agendamentos WHERE id = %s",
            (id,)
        )

        agendamento = cursor.fetchone()

        if not agendamento:
            return "Agendamento não encontrado!", 404

        cursor.execute(
            "DELETE FROM agendamentos WHERE id = %s",
            (id,)
        )

        banco.commit()

        return redirect("/admin/agendamentos")

    except Exception as erro:
        if banco:
            banco.rollback()

        print(f"Erro ao excluir agendamento pelo administrador: {erro}")
        return "Não foi possível excluir o agendamento.", 500

    finally:
        if cursor:
            cursor.close()

        if banco:
            banco.close()


# FORMULARIO DE AGENDAMENTO

@app.route("/agendamento", methods=["GET"])
def abrir_agendamento():
    if "usuario_id" not in session:
        return redirect("/")

    return render_template("FormAgendamento/FA.html")



# SALVAR AGENDAMENTO

@app.route("/salvar-agendamento", methods=["POST"])
def salvar_agendamento():
    try:
        if "usuario_id" not in session:
            return redirect("/")

        # RECEBER E TRATAR OS DADOS

        nome = request.form.get("Nome", "").strip()
        email = request.form.get("Email", "").strip()
        matricula = request.form.get("Matricula", "").strip()
        telefone = request.form.get("Telefone", "").strip()
        servico = request.form.get("Servico", "").strip()
        data = request.form.get("Data", "").strip()
        horario = request.form.get("Horario", "").strip()
        descricao = request.form.get("Descricao", "").strip()

        # VERIFICAR CAMPOS OBRIGATORIOS

        if not all([
            nome, email, matricula, telefone,
            servico, data, horario, descricao
        ]):
            return "Preencha todos os campos obrigatórios!", 400

        # VALIDAR NOME

        if len(nome) < 5:
            return "O nome deve possuir pelo menos 5 caracteres!", 400

        # VALIDAR EMAIL

        if "@" not in email or "." not in email.split("@")[-1]:
            return "Informe um e-mail válido!", 400

        # VALIDAR SERVICO

        servicos_permitidos = [
            "manutencao",
            "internet",
            "sistemas",
            "instalacao",
            "outros"
        ]

        if servico not in servicos_permitidos:
            return "Tipo de atendimento inválido!", 400

        # VALIDAR DATA

        try:
            datetime.strptime(data, "%Y-%m-%d")
        except ValueError:
            return "Data inválida!", 400

        # VALIDAR HORARIO

        horarios_permitidos = [
            "08:00",
            "09:00",
            "10:00",
            "14:00",
            "15:00",
            "16:00"
        ]

        if horario not in horarios_permitidos:
            return "Horário inválido!", 400

        # VALIDAR DESCRICAO

        if len(descricao) > 900:
            return "A descrição deve ter no máximo 900 caracteres!", 400

        # CONECTAR AO BANCO

        banco = conectar_banco()
        cursor = banco.cursor()

        sql = """
            INSERT INTO agendamentos
            (usuario_id, nome, email, matricula, telefone, servico,
             data_agendamento, horario, descricao)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        valores = (
            session["usuario_id"],
            nome,
            email,
            matricula,
            telefone,
            servico,
            data,
            horario,
            descricao
        )

        cursor.execute(sql, valores)
        banco.commit()

        cursor.close()
        banco.close()

        flash("Agendamento realizado com sucesso!", "sucesso")
        return redirect("/agendamento")

    except Exception as erro:
        print(f"Erro ao salvar agendamento: {erro}")
        return "Não foi possível salvar o agendamento. Tente novamente.", 500


# EXECUTAR A APLICACAO

if __name__ == "__main__":
    app.run(debug=False)
