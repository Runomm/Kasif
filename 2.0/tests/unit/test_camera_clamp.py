"""Bilinen kameraya göre odak kırpma (kasif.nested.clamped; MOTOR.md, "Kamera bilgisi verilirse"). Ekran kartı
gerekmez: işlev yalnız sayılarla çalışır."""

import pytest
import torch

from kasif.nested import CLAMP, clamped


def camera(focals: list[float], center: tuple[float, float] = (252.0, 140.0)) -> torch.Tensor:
    """Pencerenin kareleri için kamera matrisleri (1, N, 3, 3); fy = fx."""
    matrices = torch.zeros(1, len(focals), 3, 3)
    for k, focal in enumerate(focals):
        matrices[0, k] = torch.tensor([[focal, 0.0, center[0]], [0.0, focal, center[1]], [0.0, 0.0, 1.0]])
    return matrices


def test_focal_inside_the_band_is_kept_and_outside_is_pulled_to_its_edge() -> None:
    known = camera([379.0] * 4).double()  # Mini 3'ün kalibrasyonu, 504 × 280'de
    own = camera([373.0, 541.0, 300.0, 379.0 * (1 + CLAMP)], center=(251.0, 139.0))  # ileri, dik, kısa, tam sınırda
    result = clamped(own, known)
    focal = result[0, :, 0, 0]
    assert focal[0].item() == pytest.approx(373.0)  # %1,6 sapma: Nested'inki kalır
    assert focal[1].item() == pytest.approx(379.0 * (1 + CLAMP))  # yere dik bakış (+%42): üst sınıra
    assert focal[2].item() == pytest.approx(379.0 / (1 + CLAMP))  # alt sınıra
    assert focal[3].item() == pytest.approx(379.0 * (1 + CLAMP))
    assert torch.equal(result[..., 1, 1], result[..., 0, 0])  # fx ve fy aynı çarpanla
    assert torch.equal(result[..., :2, 2], own[..., :2, 2])  # merkez Nested'in
    assert result.dtype == own.dtype
    assert torch.equal(own[0, 1, 0, 0], torch.tensor(541.0))  # girdi değişmez


def test_aspect_ratio_of_the_own_camera_is_kept() -> None:
    known = camera([379.0])
    own = camera([541.0])
    own[0, 0, 1, 1] = 545.0  # fy biraz farklı
    result = clamped(own, known)
    assert result[0, 0, 1, 1].item() / result[0, 0, 0, 0].item() == pytest.approx(545.0 / 541.0)
