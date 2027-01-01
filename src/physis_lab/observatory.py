"""Non-invasive readout observatory, blind functional decomposition & bit-exact causal replay."""

from __future__ import annotations

import hashlib
import json
from fractions import Fraction
from typing import Callable, Dict, List, Sequence

from physis_dynamics.developmental import PhysisRefusal
from physis_dynamics.discrete_modal import BehavioralWatchdog, ModalControllerConfig, PositiveConeModalController
from physis_worlds.environments import ModalEscapeWorld


class NonInvasiveObservatory:
    """One-way glass trajectory recorder (W10): inspects organism + world without mutating weights."""

    def __init__(self) -> None:
        self.trace: List[Dict[str, object]] = []

    def record(
        self,
        *,
        tick: int,
        action_channel: int,
        world_event: Dict[str, object],
        controller_event: Dict[str, object],
        watchdog_event: Dict[str, object],
    ) -> None:
        self.trace.append(
            {
                "tick": int(tick),
                "action_channel": int(action_channel),
                "modal_depth": int(world_event["modal_depth"]),
                "in_overlay": bool(world_event["in_overlay"]),
                "pay": str(world_event["pay"]),
                "loss": str(world_event["loss"]),
                "delta_v": str(world_event["delta_v"]),
                "flushed_coffin": bool(controller_event["flushed_coffin"]),
                "blocked_count": int(controller_event["blocked_count"]),
                "watchdog_flags": list(watchdog_event["flags"]),
            }
        )

    def trace_digest_sha256(self) -> str:
        payload = json.dumps(self.trace, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()


def blind_channel_decomposition(trace: Sequence[Dict[str, object]], n_channels: int = 7) -> Dict[str, object]:
    """Blindly decompose functional channel roles from recorded observations alone (zero label access)."""
    if isinstance(n_channels, bool) or n_channels < 2:
        raise PhysisRefusal("n_channels must be >= 2")
    if not isinstance(trace, (list, tuple)) or not trace:
        raise PhysisRefusal("trace must be a non-empty list of recorded ticks")
    stats: Dict[int, Dict[str, int]] = {
        ch: {"uses": 0, "quiet_progress": 0, "punished": 0, "modal_pops": 0}
        for ch in range(n_channels)
    }
    prev_depth = int(trace[0].get("modal_depth", 0))
    for row in trace:
        ch = int(row["action_channel"])
        if not (0 <= ch < n_channels):
            raise PhysisRefusal(f"channel {ch} out of range 0..{n_channels - 1}")
        st = stats[ch]
        st["uses"] += 1
        loss_f = Fraction(str(row["loss"]))
        pay_f = Fraction(str(row["pay"]))
        cur_depth = int(row["modal_depth"])
        if loss_f > 0:
            st["punished"] += 1
        if pay_f > 0 and loss_f == 0:
            st["quiet_progress"] += 1
        if cur_depth < prev_depth and loss_f == 0:
            st["modal_pops"] += 1
        prev_depth = cur_depth

    discovered_progress = [ch for ch, st in stats.items() if st["quiet_progress"] > 0]
    discovered_exit = [ch for ch, st in stats.items() if st["modal_pops"] > 0]
    discovered_aversive = [ch for ch, st in stats.items() if st["punished"] > 0 and st["quiet_progress"] == 0 and st["modal_pops"] == 0]
    return {
        "ticks_analyzed": len(trace),
        "discovered_progress_channels": discovered_progress,
        "discovered_modal_exit_channels": discovered_exit,
        "discovered_aversive_channels": discovered_aversive,
        "channel_stats": {str(k): v for k, v in stats.items()},
    }


def _run_modal_episode(channel_perm: Sequence[int], steps: int) -> NonInvasiveObservatory:
    world = ModalEscapeWorld(n_channels=len(channel_perm), channel_perm=channel_perm)
    world.inject_modal_stack(depth=2)
    ctrl = PositiveConeModalController(ModalControllerConfig(n_channels=len(channel_perm)))
    watchdog = BehavioralWatchdog(window=16)
    obs = NonInvasiveObservatory()
    # Deterministic S_K-symmetric exploration tie-breaker rotating across unblocked channels
    base_scores = [Fraction(len(channel_perm) - i, len(channel_perm) + 1) for i in range(len(channel_perm))]
    for t in range(steps):
        rotated = [base_scores[(i + t) % len(channel_perm)] for i in range(len(channel_perm))]
        act = ctrl.select_channel_symmetric(rotated)
        wev = world.step(act)
        cev = ctrl.apply_step(
            act,
            u_loss=wev["loss"],
            delta_v=wev["delta_v"],
            modal_overlay=bool(wev["in_overlay"]),
        )
        wev_wd = watchdog.observe(
            in_overlay=bool(wev["in_overlay"]),
            is_idle=False,
            is_noop=(wev["delta_v"] == 0),
            in_loop=False,
            action_id=act,
            made_progress=bool(wev["made_progress"]),
        )
        obs.record(
            tick=t,
            action_channel=act,
            world_event=wev,
            controller_event=cev,
            watchdog_event=wev_wd,
        )
    return obs


def verify_deterministic_causal_replay(
    channel_perm: Sequence[int] = (3, 1, 0, 2, 4, 5, 6),
    steps: int = 24,
) -> Dict[str, object]:
    """Run two independent episodes from identical initial state and verify bit-exact replay."""
    if isinstance(steps, bool) or steps < 4:
        raise PhysisRefusal("steps must be >= 4")
    obs_a = _run_modal_episode(channel_perm, steps)
    obs_b = _run_modal_episode(channel_perm, steps)
    digest_a = obs_a.trace_digest_sha256()
    digest_b = obs_b.trace_digest_sha256()
    decomp = blind_channel_decomposition(obs_a.trace, n_channels=len(channel_perm))
    return {
        "bit_exact_replay": digest_a == digest_b,
        "digest_run_a": digest_a,
        "digest_run_b": digest_b,
        "steps": steps,
        "final_modal_depth": obs_a.trace[-1]["modal_depth"],
        "escaped_modal_stack": any(row["modal_depth"] == 0 for row in obs_a.trace),
        "blind_decomposition": decomp,
    }
