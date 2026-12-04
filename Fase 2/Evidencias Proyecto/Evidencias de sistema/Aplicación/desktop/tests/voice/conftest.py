"""Aísla las pruebas de voz de la configuración guardada en el computador."""

import pytest


@pytest.fixture(autouse=True)
def isolated_local_app_data(monkeypatch, tmp_path):
    # El micrófono elegido se guarda en %LOCALAPPDATA%\ErgoSense\audio.json. Sin esto,
    # una elección hecha en el equipo que ejecuta las pruebas cambia su resultado.
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
