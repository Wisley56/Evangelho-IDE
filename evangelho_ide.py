"""Ponto de entrada da IDE (usado para gerar o EvangelhoIDE.exe).

    py evangelho_ide.py [programa.ev]
"""

import sys

from ide.app import abrir_ide

if __name__ == "__main__":
    abrir_ide(sys.argv[1] if len(sys.argv) > 1 else None)
