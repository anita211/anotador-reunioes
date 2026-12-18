"""Escreve no arquivo dado quantos WAVs ainda estão na fila (0 = nada gravando nem para processar)."""
import os
import sys

sys.path.insert(0, os.getcwd())
from anotador.config import Config  # noqa: E402

rec = Config().work_dir / "rec"
n = len(list(rec.glob("*.wav"))) if rec.is_dir() else 0
open(sys.argv[1], "w").write(str(n))
