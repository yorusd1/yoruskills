"""Check two calibrated world-space attachment frames over one continuous hold."""
import math
import numpy as np


def _frames(matrices, n):
    m = np.asarray(matrices, dtype=float)
    if m.shape != (n, 4, 4) or not np.isfinite(m).all():
        raise ValueError("Expected one finite 4x4 world transform per sample")
    if not np.allclose(m[:, 3], [0, 0, 0, 1], rtol=0, atol=1e-6):
        raise ValueError("Expected translation in the last column")
    axes = m[:, :3, :3]
    length = np.linalg.norm(axes, axis=1)
    if (length < 1e-10).any():
        raise ValueError("Singular grip marker")
    if not np.allclose(length, length[0], atol=1e-7, rtol=1e-4):
        raise ValueError("Animated marker scale. Check the hand and handle geometry")
    rot = axes / length[:, None, :]
    if (np.linalg.det(rot) <= 0).any() or not np.allclose(
            rot.transpose(0, 2, 1) @ rot, np.eye(3), rtol=0, atol=1e-4):
        raise ValueError("Use right-handed grip markers without shear")
    return m[:, :3, 3], rot


def inspect(hand, grip, frames, width):
    """Compare matched contact points and full bases against the calibrated fit."""
    times = np.asarray(frames, dtype=float)
    if (times.ndim != 1 or len(times) < 2 or not np.isfinite(times).all()
            or (np.diff(times) <= 0).any()):
        raise ValueError("Need at least two increasing sample times for a hold")
    if not math.isfinite(width) or width <= 0:
        raise ValueError("Measure a positive hand width in world units")
    hp, hr = _frames(hand, len(times))
    gp, gr = _frames(grip, len(times))
    gap = np.linalg.norm(gp - hp, axis=1)
    # atan2 preserves small angles and catches a half-turn about the grip axis.
    rel = hr.transpose(0, 2, 1) @ gr
    skew = rel - rel.transpose(0, 2, 1)
    sin2 = np.linalg.norm(skew[:, (2, 0, 1), (1, 2, 0)], axis=1)
    angle = np.degrees(np.arctan2(sin2, np.trace(rel, axis1=1, axis2=2) - 1))
    linear, angular = float(width) * .001, .1
    bad = np.flatnonzero((gap > linear) | (angle > angular))
    return dict(passed=not len(bad), samples=len(times),
                max_gap=float(gap.max()), gap_frame=float(times[gap.argmax()]),
                max_angle_deg=float(angle.max()), angle_frame=float(times[angle.argmax()]),
                gap_limit=linear, angle_limit_deg=angular, failed_samples=len(bad),
                first_failure=float(times[bad[0]]) if len(bad) else None)


class Hold:
    """Measure independently evaluated Blender markers during saved-action readback."""
    def __init__(self, scene, spec, start, end, samples):
        if not isinstance(spec, (list, tuple)) or len(spec) != 5:
            raise ValueError("Expected hand marker, weapon marker, hand width, first, last")
        hand, grip, width, first, last = spec
        self.width = float(width)
        self.first, self.last = float(first), float(last)
        if not start <= self.first < self.last <= end or not all(
                (f * samples).is_integer() for f in (self.first, self.last)):
            raise ValueError("Cover both hold endpoints on the sample grid, including loop closure")
        if hand == grip:
            raise ValueError("Use separate hand and weapon markers")
        self.markers = [scene.objects[key] for key in (hand, grip)]
        self.frames, self.hand, self.grip = [], [], []

    def sample(self, graph, time):
        if self.first <= time <= self.last:
            self.frames.append(time)
            for marker, track in zip(self.markers, (self.hand, self.grip)):
                track.append(np.array(marker.evaluated_get(graph).matrix_world, dtype=float))

    def report(self):
        result = inspect(self.hand, self.grip, self.frames, self.width)
        result.update(hand=self.markers[0].name, grip=self.markers[1].name,
                      first=self.first, last=self.last)
        return result
