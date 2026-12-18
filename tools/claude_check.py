"""Roda o mesmo comando de resumo do anotador e grava a saída completa (diagnóstico)."""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.getcwd())
from anotador import summarizer  # noqa: E402

out = open(sys.argv[1], "w", encoding="utf-8")
cmd = summarizer._resolve("claude")
out.write("cmd: %s\n" % cmd)
for label, args in (
    ("version", [cmd, "--version"]),
    ("flags do anotador", [cmd, "-p", "--no-session-persistence", "--tools", "",
                           "--strict-mcp-config", "--disable-slash-commands"]),
    ("so -p", [cmd, "-p"]),
):
    try:
        r = subprocess.run(args, input="Responda apenas: ok", capture_output=True, text=True,
                           encoding="utf-8", timeout=180, cwd=tempfile.gettempdir(),
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        out.write("=== %s: code=%s\nstdout: %s\nstderr: %s\n" % (label, r.returncode, r.stdout[:1500], r.stderr[:1500]))
    except Exception as e:
        out.write("=== %s: erro %r\n" % (label, e))
    out.flush()
out.close()
