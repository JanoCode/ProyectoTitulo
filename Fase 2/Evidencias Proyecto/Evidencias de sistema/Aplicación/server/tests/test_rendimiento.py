"""Pruebas de rendimiento de la API (Plan de pruebas: tipo Rendimiento, RNF-09).

RNF-09 exige que el 95 % de las solicitudes responda en 1 s o menos. Estas pruebas
lo verifican de forma automatizada con una sesión de uso típica; la medición de
30 minutos contra PostgreSQL en Docker se realiza en la validación del Sprint 06.
"""

import statistics
import string
import time
from datetime import UTC, datetime

from tests.test_settings import bearer, create_account_and_token

MAX_P95_SECONDS = 1.0


def letters(number):
    """Palabra única de solo letras, porque las frases no admiten números."""
    word = ""
    while True:
        number, rest = divmod(number, 26)
        word = string.ascii_lowercase[rest] + word
        if number == 0:
            return word
        number -= 1


def timed(call, *args, **kwargs):
    started = time.perf_counter()
    response = call(*args, **kwargs)
    elapsed = time.perf_counter() - started
    assert response.status_code < 400, response.text
    return response, elapsed


def test_rnf_09_el_95_por_ciento_de_las_solicitudes_responde_en_1_s_o_menos(client):
    headers = bearer(create_account_and_token(client, "rendimiento@example.com"))
    durations = []
    for round_number in range(20):
        # Lo que hace la aplicación durante el uso: sesión, pausa, configuración,
        # macros y aplicaciones.
        session, elapsed = timed(
            client.post,
            "/api/v1/usage-sessions",
            headers=headers,
            json={"started_at": datetime.now(UTC).isoformat()},
        )
        durations.append(elapsed)
        session_id = session.json()["id"]
        pause, elapsed = timed(
            client.post,
            f"/api/v1/usage-sessions/{session_id}/breaks",
            headers=headers,
            json={"started_at": datetime.now(UTC).isoformat()},
        )
        durations.append(elapsed)
        for call, url, body in [
            (client.patch, f"/api/v1/breaks/{pause.json()['id']}", {}),
            (client.patch, "/api/v1/settings", {"inactivity_break_minutes": 15}),
            (client.get, "/api/v1/settings", None),
            (
                client.post,
                "/api/v1/macros",
                {
                    "name": f"Macro {round_number}",
                    "triggers": [
                        {
                            "trigger_type": "VOICE",
                            "trigger_value": f"abrir {letters(round_number)}",
                        }
                    ],
                    "actions": [
                        {"action_type": "OPEN_URL", "action_value": "https://duoc.cl"}
                    ],
                },
            ),
            (client.get, "/api/v1/macros", None),
            (client.patch, f"/api/v1/usage-sessions/{session_id}", {}),
        ]:
            kwargs = {"headers": headers}
            if body is not None:
                kwargs["json"] = body
            _, elapsed = timed(call, url, **kwargs)
            durations.append(elapsed)
    p95 = statistics.quantiles(durations, n=20)[18]  # percentil 95
    assert len(durations) == 160
    assert p95 <= MAX_P95_SECONDS, f"p95 de {p95 * 1000:.0f} ms"


def test_listar_muchas_macros_sigue_respondiendo_rapido(client):
    # Las macros se cargan con sus activadores y acciones en pocas consultas: con
    # 100 macros, el listado no se vuelve lento (RNF-09).
    headers = bearer(create_account_and_token(client, "muchas@example.com"))
    for number in range(100):
        timed(
            client.post,
            "/api/v1/macros",
            headers=headers,
            json={
                "name": f"Macro {number}",
                "triggers": [
                    {
                        "trigger_type": "VOICE",
                        "trigger_value": f"macro {letters(number)}",
                    }
                ],
                "actions": [
                    {"action_type": "TYPE_TEXT", "action_value": "hola"},
                    {"action_type": "KEY_PRESS", "action_value": "enter"},
                ],
            },
        )
    response, elapsed = timed(client.get, "/api/v1/macros", headers=headers)
    assert len(response.json()) == 100
    assert elapsed <= MAX_P95_SECONDS, f"{elapsed * 1000:.0f} ms"
