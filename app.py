import importlib.util
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONEXAO_DIR = os.path.join(BASE_DIR, "Conexao")
sys.path.insert(0, CONEXAO_DIR)

spec = importlib.util.spec_from_file_location("conexao_app", os.path.join(CONEXAO_DIR, "app.py"))
conexao_app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(conexao_app)

app = conexao_app.app