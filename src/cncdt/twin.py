"""Digital Twin state: causal replay, independent of the AI model's training."""
from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import time
import uuid

import numpy as np

from .common import finite, now


@dataclass(frozen=True)
class Event:
    event_id: str
    cutter_id: str
    cut_id: int
    source_hash: str
    features: np.ndarray


@dataclass
class TwinState:
    cutter_id: str
    cut_id: int = 0
    mode: str = "recorded_data_replay"
    estimated_wear_um: float | None = None
    model_id: str = ""
    last_event_id: str | None = None
    processed_at: str | None = None
    source_record: str | None = None
    data_status: str = "warming_up"
    feature_summary: dict | None = None
    optional_user_threshold_um: float | None = None
    inference_ms: float | None = None
    processing_ms: float | None = None


class ToolTwin:
    def __init__(self, predictor, cutter_id="c6", log_dir=None):
        self.predictor = predictor
        self.log_dir = Path(log_dir) if log_dir else None
        self.reset(cutter_id)

    def reset(self, cutter_id):
        self.run_id = str(uuid.uuid4())
        self.state = TwinState(cutter_id=cutter_id, model_id=self.predictor.model_id)
        self.history = deque(maxlen=self.predictor.length)
        self.seen = set()
        self._log("reset", {"cutter_id": cutter_id})

    def _log(self, kind, value):
        if self.log_dir:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            with (self.log_dir / (self.run_id + ".jsonl")).open("a") as stream:
                stream.write(json.dumps({"run_id": self.run_id, "event": kind,
                                         "recorded_at": now(), **value}, ensure_ascii=False) + "\n")

    def process(self, event: Event):
        start = time.perf_counter()
        values = np.asarray(event.features, dtype=np.float32)
        if values.shape != (49,):
            raise ValueError("Event chỉ chứa 49 features; không nhận nhãn wear.")
        finite(values, "Replay features")
        if not event.event_id or not event.source_hash or event.cut_id < 1:
            raise ValueError("Event thiếu định danh/provenance hoặc cut_id không hợp lệ.")
        new_cutter = event.cutter_id != self.state.cutter_id
        if not new_cutter and event.event_id in self.seen:
            self._log("rejected_duplicate", {"event_id": event.event_id})
            raise ValueError("Event bị trùng.")
        if event.cut_id != (1 if new_cutter else self.state.cut_id + 1):
            self._log("rejected_order", {"event_id": event.event_id, "cut_id": event.cut_id})
            raise ValueError("Cut sai thứ tự hoặc bị thiếu; reset có chủ ý trước khi replay lại.")
        if not new_cutter and self.state.source_record and self.state.source_record != event.source_hash:
            raise ValueError("Nguồn record thay đổi giữa replay.")
        next_history = [*([] if new_cutter else self.history), values][-self.predictor.length:]
        estimate, inference_ms = None, None
        if len(next_history) == self.predictor.length:
            before = time.perf_counter()
            estimate = self.predictor(np.stack(next_history))
            if not np.isfinite(estimate):
                raise ValueError("AI trả dự đoán không hữu hạn; trạng thái chưa cập nhật.")
            inference_ms = (time.perf_counter()-before)*1000
        if new_cutter:
            self.reset(event.cutter_id)
        self.history.append(values.copy())
        self.seen.add(event.event_id)
        self.state = TwinState(cutter_id=event.cutter_id, cut_id=event.cut_id,
                               estimated_wear_um=estimate, model_id=self.predictor.model_id,
                               last_event_id=event.event_id, processed_at=now(),
                               source_record=event.source_hash,
                               data_status="predicted" if estimate is not None else "warming_up",
                               feature_summary={"Fx_mean_N": float(values[0]),
                                                "Fy_mean_N": float(values[7]),
                                                "Fz_mean_N": float(values[14])},
                               inference_ms=inference_ms,
                               processing_ms=(time.perf_counter()-start)*1000)
        self._log("state_updated", asdict(self.state))
        return self.state


def replay_events(record, cutter_id, source_hash):
    # Intentionally only X/cut_ids are consumed. y is not copied into Event.
    for cut_id, features in zip(record["cut_ids"], record["X"], strict=True):
        yield Event(f"{source_hash}:{cutter_id}:{int(cut_id)}",
                    cutter_id, int(cut_id), source_hash, features)
