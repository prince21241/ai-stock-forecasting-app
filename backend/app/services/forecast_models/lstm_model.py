"""Optional LSTM forecast model with panel pretrain + fine-tune timing."""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

try:
    import torch
    from torch import nn

    HAS_TORCH = True
except ImportError:  # pragma: no cover - optional dependency
    HAS_TORCH = False
    torch = None  # type: ignore[assignment]
    nn = None  # type: ignore[assignment]


@dataclass(frozen=True)
class TransferLearningTiming:
    available: bool
    from_scratch_seconds: float | None
    fine_tune_seconds: float | None
    speedup_percent: float | None
    message: str


if HAS_TORCH:

    class _LSTMNet(nn.Module):
        def __init__(self, input_size: int = 1, hidden_size: int = 16) -> None:
            super().__init__()
            self.lstm = nn.LSTM(input_size=input_size, hidden_size=hidden_size, batch_first=True)
            self.head = nn.Linear(hidden_size, 1)

        def forward(self, sequence: torch.Tensor) -> torch.Tensor:
            output, _ = self.lstm(sequence)
            return self.head(output[:, -1, :]).squeeze(-1)


@dataclass
class LSTMModelState:
    weights: object
    feature_mean: float
    feature_std: float
    seq_len: int


class LSTMForecastModel:
    """Sequence LSTM over trailing returns. Requires optional torch extra."""

    name = "lstm_transfer_v1"

    def __init__(
        self,
        *,
        seq_len: int = 20,
        epochs: int = 40,
        fine_tune_epochs: int = 12,
        hidden_size: int = 16,
        pretrained_state: LSTMModelState | None = None,
    ) -> None:
        self.seq_len = seq_len
        self.epochs = epochs
        self.fine_tune_epochs = fine_tune_epochs
        self.hidden_size = hidden_size
        self.pretrained_state = pretrained_state
        self.last_timing = TransferLearningTiming(
            available=False,
            from_scratch_seconds=None,
            fine_tune_seconds=None,
            speedup_percent=None,
            message="Timing not measured yet.",
        )

    def _sequences(
        self, features: np.ndarray, targets: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        # Use first feature column (prev_return) as the sequence signal when available.
        if features.ndim == 2 and features.shape[1]:
            series = features[:, 0]
        else:
            series = features.reshape(-1)
        xs: list[np.ndarray] = []
        ys: list[float] = []
        for index in range(self.seq_len, len(series)):
            xs.append(series[index - self.seq_len : index])
            ys.append(float(targets[index]))
        if not xs:
            return np.zeros((0, self.seq_len)), np.zeros(0)
        return np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)

    def _train(
        self,
        x: np.ndarray,
        y: np.ndarray,
        *,
        epochs: int,
        init_state: LSTMModelState | None = None,
    ) -> LSTMModelState:
        assert HAS_TORCH and torch is not None and nn is not None
        mean = float(np.mean(x)) if len(x) else 0.0
        std = float(np.std(x)) if len(x) else 1.0
        std = max(std, 1e-6)
        x_norm = (x - mean) / std
        model = _LSTMNet(hidden_size=self.hidden_size)
        if init_state is not None:
            model.load_state_dict(init_state.weights)  # type: ignore[arg-type]
        optimizer = torch.optim.Adam(model.parameters(), lr=1e-2)
        loss_fn = nn.MSELoss()
        tensor_x = torch.tensor(x_norm[:, :, None], dtype=torch.float32)
        tensor_y = torch.tensor(y, dtype=torch.float32)
        model.train()
        for _ in range(epochs):
            optimizer.zero_grad()
            pred = model(tensor_x)
            loss = loss_fn(pred, tensor_y)
            loss.backward()
            optimizer.step()
        return LSTMModelState(model.state_dict(), mean, std, self.seq_len)

    def fit(self, features: np.ndarray, targets: np.ndarray) -> LSTMModelState:
        if not HAS_TORCH:
            raise RuntimeError("PyTorch is not installed. Install backend optional extra: lstm")
        x, y = self._sequences(features, targets)
        if len(y) < 10:
            # Degenerate fit: predict zeros.
            empty = _LSTMNet(hidden_size=self.hidden_size)
            return LSTMModelState(empty.state_dict(), 0.0, 1.0, self.seq_len)

        scratch_start = time.perf_counter()
        scratch = self._train(x, y, epochs=self.epochs)
        scratch_seconds = time.perf_counter() - scratch_start

        fine_start = time.perf_counter()
        init = self.pretrained_state or scratch
        fine = self._train(x, y, epochs=self.fine_tune_epochs, init_state=init)
        fine_seconds = time.perf_counter() - fine_start

        speedup = None
        if scratch_seconds > 0:
            speedup = round(max(0.0, (1.0 - fine_seconds / scratch_seconds) * 100), 1)
        self.last_timing = TransferLearningTiming(
            available=True,
            from_scratch_seconds=round(scratch_seconds, 3),
            fine_tune_seconds=round(fine_seconds, 3),
            speedup_percent=speedup,
            message=(
                f"Fine-tune {fine_seconds:.2f}s vs scratch {scratch_seconds:.2f}s"
                + (f" ({speedup}% faster)." if speedup is not None else ".")
            ),
        )
        return fine

    def predict(self, model: object, row: np.ndarray) -> float:
        if not HAS_TORCH or torch is None:
            return 0.0
        assert isinstance(model, LSTMModelState)
        net = _LSTMNet(hidden_size=self.hidden_size)
        net.load_state_dict(model.weights)  # type: ignore[arg-type]
        net.eval()
        # Build a flat sequence from the single row by repeating prev_return.
        value = float(row[0]) if len(row) else 0.0
        sequence = np.full(model.seq_len, value, dtype=float)
        sequence = (sequence - model.feature_mean) / max(model.feature_std, 1e-6)
        with torch.no_grad():
            tensor = torch.tensor(sequence[None, :, None], dtype=torch.float32)
            return float(net(tensor).item())


def pretrain_lstm_on_panel(
    feature_sets: list[np.ndarray],
    target_sets: list[np.ndarray],
) -> LSTMModelState | None:
    if not HAS_TORCH or not feature_sets:
        return None
    model = LSTMForecastModel(epochs=25, fine_tune_epochs=8)
    features = np.vstack(feature_sets)
    targets = np.concatenate(target_sets)
    return model.fit(features, targets)
