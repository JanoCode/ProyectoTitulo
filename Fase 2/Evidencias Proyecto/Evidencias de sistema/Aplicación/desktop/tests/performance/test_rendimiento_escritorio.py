"""Pruebas de rendimiento automatizadas (Plan de pruebas: tipo Rendimiento).

Verifican, con los componentes reales y sin cámara ni micrófono, la parte de cada
requisito que depende del software. Las mediciones completas con dispositivos, en
el computador de referencia, siguen en scripts/measure_gestures.py (RNF-05, RNF-06
y RNF-08) y en la validación de voz con dispositivos (RNF-07).
"""

import time

import numpy as np
import pytest

from ergosense.actions.action import Action
from ergosense.gestures.classifier import Gesture
from ergosense.gestures.hand import Hand
from ergosense.gestures.hand_tracker import HandTracker
from ergosense.gestures.pipeline import GesturePipeline
from ergosense.voice.recognizer import SAMPLE_RATE, VoiceModelMissing, create_recognizer

SCREEN = (0, 0, 1920, 1080)
HAND = Hand(image_points=[(320.0, 240.0)] * 21, world_points=[(0.0, 0.0, 0.0)] * 21)
MIN_FPS = 15  # RNF-05
MAX_GESTURE_SECONDS = 0.2  # RNF-06
MAX_VOICE_SECONDS = 1.5  # RNF-07


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class ScriptedClassifier:
    """Clasificador falso: entrega el gesto que la prueba indica en cada cuadro."""

    def __init__(self):
        self.gesture = Gesture.POINT

    def classify(self, points):
        return Gesture.NONE if points is None else self.gesture


def test_rnf_05_la_deteccion_de_la_mano_procesa_al_menos_15_cuadros_por_segundo():
    # Imagen sin mano: MediaPipe busca la palma en cada cuadro, el caso más costoso.
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    pipeline = GesturePipeline(SCREEN, time.monotonic)
    tracker = HandTracker()
    try:
        for _ in range(3):  # el primer cuadro incluye la preparación del modelo
            tracker.detect(frame)
        frames = 30
        started = time.perf_counter()
        for _ in range(frames):
            pipeline.process(tracker.detect(frame), (640, 480))
        fps = frames / (time.perf_counter() - started)
    finally:
        tracker.close()
    assert fps >= MIN_FPS, f"{fps:.1f} cuadros por segundo"


def test_rnf_06_el_click_se_decide_en_200_ms_o_menos_a_15_cuadros_por_segundo():
    # Peor caso permitido por RNF-05: un cuadro cada 1/15 s. El gesto debe
    # mantenerse unos cuadros para contar (PB-13); se mide desde el primer cuadro
    # con el índice abajo hasta el cuadro en que se decide el click derecho.
    clock, classifier = FakeClock(), ScriptedClassifier()
    pipeline = GesturePipeline(SCREEN, clock, classifier=classifier)
    interval = 1 / MIN_FPS
    for _ in range(5):  # mano abierta, estable
        pipeline.process(HAND, (640, 480))
        clock.now += interval
    classifier.gesture = Gesture.INDEX_DOWN
    first_frame = clock.now
    processing = 0.0
    for _ in range(10):
        started = time.perf_counter()
        step = pipeline.process(HAND, (640, 480))
        processing += time.perf_counter() - started
        if Action.RIGHT_CLICK in step.actions:
            break
        clock.now += interval
    else:
        pytest.fail("El click derecho nunca se decidió")
    latency = clock.now - first_frame + processing
    assert latency <= MAX_GESTURE_SECONDS, f"{latency * 1000:.0f} ms"


def test_el_procesamiento_de_un_cuadro_sin_mediapipe_toma_menos_de_5_ms():
    # Clasificador, estabilizador, intérprete y cursor reales: no deben consumir el
    # tiempo de un cuadro, que a 15 cuadros por segundo es de 66 ms.
    pipeline = GesturePipeline(SCREEN, time.monotonic)
    rng = np.random.default_rng(7)
    hands = [
        Hand(
            image_points=[tuple(p) for p in rng.uniform(0, 480, (21, 2))],
            world_points=[tuple(p) for p in rng.uniform(-0.1, 0.1, (21, 3))],
        )
        for _ in range(200)
    ]
    durations = []
    for hand in hands:
        started = time.perf_counter()
        pipeline.process(hand, (640, 480))
        durations.append(time.perf_counter() - started)
    p95 = float(np.percentile(durations, 95))
    assert p95 < 0.005, f"p95 de {p95 * 1000:.2f} ms"


def test_rnf_07_vosk_reconoce_mas_rapido_que_el_tiempo_real():
    # Un comando dura alrededor de 1 s. Si Vosk procesa el audio a menos de la
    # mitad del tiempo real, la frase queda reconocida muy por debajo de 1,5 s.
    try:
        recognizer = create_recognizer()
    except VoiceModelMissing:
        pytest.skip("El modelo de voz no está instalado en este equipo")
    block = b"\0" * (SAMPLE_RATE // 10) * 2  # 0,1 s de audio de 16 bits
    seconds_of_audio = 2.0
    started = time.perf_counter()
    for _ in range(int(seconds_of_audio * 10)):
        recognizer.AcceptWaveform(block)
    recognizer.FinalResult()
    elapsed = time.perf_counter() - started
    assert elapsed <= seconds_of_audio / 2
    assert elapsed <= MAX_VOICE_SECONDS
