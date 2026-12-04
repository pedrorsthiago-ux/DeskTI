from conexao import conectar_banco
from werkzeug.security import generate_password_hash

banco = conectar_banco()
cursor = banco.cursor()

nome = "Administrador DeskTI"
email = "admin@deskti.com"
senha = generate_password_hash("1430748")
tipo_usuario = "Administrador"

sql = """
UPDATE usuarios
SET senha = %s
WHERE email = %s
"""

valores = (senha, email)

cursor.execute(sql, valores)
banco.commit()

print("Usuário cadastrado com sucesso!")

cursor.close()
banco.close()
