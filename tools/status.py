"""Diagnóstico do Anotador: log, gravação em andamento, dispositivos e notas sem resumo.

Uso: .venv\\Scripts\\pythonw.exe tools\\status.py <arquivo_de_saida>
(Rodar fora de apps "empacotados" para ver a pasta real de %LOCALAPPDATA%.)
"""
import glob
import os
import sys
import time
import traceback
import wave

sys.path.insert(0, os.getcwd())


def main(out_path: str) -> None:
    out = open(out_path, "w", encoding="utf-8")
    try:
        import numpy as np

        from anotador.config import load_config, Config

        work = Config().work_dir
        cfg = load_config(work / "config.json")
        lines = open(work / "anotador.log", encoding="utf-8", errors="replace").readlines()
        out.write("--- log ---\n" + "".join(l for l in lines[-10:] if "httpx" not in l))

        wavs = sorted(glob.glob(str(work / "rec" / "*.wav")))
        sizes = {w: os.path.getsize(w) for w in wavs}
        time.sleep(3)
        out.write("--- gravacoes em andamento/fila ---\n")
        for w in wavs:
            with wave.open(w, "rb") as f:
                n, rate = f.getnframes(), f.getframerate()
                f.setpos(max(0, n - rate * 10))
                x = np.frombuffer(f.readframes(rate * 10), dtype="<i2").astype(np.float32) / 32768
            out.write("%s %.1f min +%d KB/3s pico10s=%.3f\n" % (
                os.path.basename(w), n / rate / 60, (os.path.getsize(w) - sizes[w]) // 1024,
                float(np.abs(x).max()) if x.size else 0.0))
        out.write("--- pendentes ---\n")
        for p in glob.glob(str(work / "pending" / "*.json")):
            out.write(os.path.basename(p) + "\n")

        out.write("--- notas sem resumo ---\n")
        for md in sorted(cfg.output_dir.glob("*.md")):
            text = md.read_text(encoding="utf-8", errors="replace")
            if "_Resumo pendente_" in text:
                out.write("PENDENTE  %s\n" % md.name)
            elif "## Resumo" not in text:
                out.write("SEM RESUMO  %s\n" % md.name)

        from comtypes import CLSCTX_ALL
        from pycaw.constants import DEVICE_STATE, EDataFlow, ERole
        from pycaw.pycaw import AudioUtilities, IAudioSessionControl2, IAudioSessionManager2

        from anotador.detector import _pid_image, find_meet_title

        enum = AudioUtilities.GetDeviceEnumerator()
        out.write("--- dispositivos ---\n")
        for flow, label in ((EDataFlow.eRender, "SAIDA"), (EDataFlow.eCapture, "ENTRADA")):
            default = enum.GetDefaultAudioEndpoint(flow.value, ERole.eConsole.value).GetId()
            devices = enum.EnumAudioEndpoints(flow.value, DEVICE_STATE.ACTIVE.value)
            for i in range(devices.GetCount()):
                dev = devices.Item(i)
                sessions = dev.Activate(IAudioSessionManager2._iid_, CLSCTX_ALL, None).QueryInterface(
                    IAudioSessionManager2).GetSessionEnumerator()
                found = []
                for j in range(sessions.GetCount()):
                    c = sessions.GetSession(j).QueryInterface(IAudioSessionControl2)
                    name = _pid_image(c.GetProcessId())
                    if name and name.lower() in ("opera.exe", "pythonw.exe"):
                        found.append("%s:%s" % (name, c.GetState()))
                out.write("%s | %s %s | %s\n" % (label, AudioUtilities.CreateDevice(dev).FriendlyName,
                                                 "PADRAO" if dev.GetId() == default else "", ", ".join(found)))
        out.write("meet: %r\n" % find_meet_title(cfg.browser_exe, cfg.title_keyword))
    except BaseException:
        out.write(traceback.format_exc())
    finally:
        out.close()


if __name__ == "__main__":
    main(sys.argv[1])
