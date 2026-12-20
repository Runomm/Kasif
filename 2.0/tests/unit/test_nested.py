"""Nested'in çıktısında bizim değiştirdiğimiz (kasif.nested): gök. Ağırlık ve ekran kartı gerekmez."""

from types import SimpleNamespace

import torch

from kasif.nested import NestedEngine


def test_the_sky_is_infinitely_far() -> None:
    """Nested göğe penceredeki yüzeylerin uzaklığını yazar; yakın duvarlı bahçede gök 4–5 m'de duvar olurdu."""
    sky, known = torch.zeros(1, 2, 4, 6), torch.eye(3).expand(1, 2, 3, 3)
    sky[:, :, :2] = 0.9
    engine = object.__new__(NestedEngine)
    engine.net = SimpleNamespace(
        da3=lambda *args: SimpleNamespace(depth=torch.full((1, 2, 4, 6), 3.0), intrinsics=known),
        da3_metric=lambda x: SimpleNamespace(sky=sky),
        _apply_metric_scaling=lambda out, metric: out,
        _apply_depth_alignment=lambda out, metric: out,
    )
    depth = engine._forward(torch.zeros(1, 2, 3, 4, 6), known).depth
    assert torch.isinf(depth[:, :, :2]).all()
    assert (depth[:, :, 2:] == 3.0).all()
