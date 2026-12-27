"""Frame-loss estimate from 802.11 sequence numbers (12 bits, sent in the clear even with WPA2).

Limits to keep in mind: the counter is per transmitter and, for QoS data, per traffic identifier;
frames we cannot hear because they are weak and frames without CSI both look like gaps. Use it
as a *relative* link-quality metric between antenna states, not as an absolute packet error rate.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

SEQ_MOD = 4096
REORDER_WINDOW = SEQ_MOD // 2


@dataclass
class LossStats:
    received: int = 0
    lost: int = 0
    retries: int = 0
    duplicates: int = 0

    @property
    def loss_rate(self) -> float:
        total = self.received + self.lost
        return self.lost / total if total else 0.0


def loss_from_sequence(seq: Iterable[int], retry: Optional[Iterable[bool]] = None) -> LossStats:
    """`seq` are 12-bit numbers in arrival order. A repeated number (a retry) is not a new frame;
    a small step backward is reordering and is ignored; a forward step of d counts d-1 lost."""
    s = LossStats()
    prev: Optional[int] = None
    retry_it = iter(retry) if retry is not None else None
    for x in seq:
        r = bool(next(retry_it)) if retry_it is not None else False
        x &= SEQ_MOD - 1
        if r:
            s.retries += 1
        if prev is None:
            s.received += 1
            prev = x
            continue
        delta = (x - prev) % SEQ_MOD
        if delta == 0:
            s.duplicates += 1
        elif delta < REORDER_WINDOW:
            s.received += 1
            s.lost += delta - 1
            prev = x
        else:
            s.duplicates += 1  # backward step: reordered or late duplicate
    return s
