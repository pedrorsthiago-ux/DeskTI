import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONEXAO_DIR = os.path.join(BASE_DIR, "Conexao")

sys.path.insert(0, CONEXAO_DIR)

from app import app
