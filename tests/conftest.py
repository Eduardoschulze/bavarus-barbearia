import os
import sys

# Permite importar os módulos do projeto (services, config...) nos testes
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
