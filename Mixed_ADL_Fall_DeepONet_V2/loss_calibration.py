"""V2-style scaled, activity-balanced planar residual loss."""

import hashlib

from mixed_core import core


TRAINING_PROTOCOL = "scaled_activity_balanced_ramp100_v2"


def model_state_sha256(model):
    digest = hashlib.sha256()
    for name, value in sorted(model.state_dict().items()):
        array = value.detach().cpu().contiguous().numpy()
        digest.update(name.encode())
        digest.update(str(array.dtype).encode())
        digest.update(str(array.shape).encode())
        digest.update(array.tobytes())
    return digest.hexdigest()


def ramped_weight(target, epoch, ramp_epochs):
    return float(target) * min(1.0, max(0.0, epoch / ramp_epochs))


def calibrated_losses(model, batch, cfg, current_weight, labels):
    import torch
    import torch.nn.functional as functional

    prediction, controller, _ = core.infer(model, batch, cfg, "planar")
    target = core.trajectory_target(batch, "planar")
    data = core.masked_normalized_mse(
        prediction, target, batch["valid_mask"], batch["time_s"], cfg,
        "planar", True, batch["activity_vector"],
    )
    zero = data.new_zeros(())
    if current_weight == 0:
        return {"total": float(cfg["training"]["data_weight"]) * data,
                "data": data, "angular": zero,
                "horizontal": zero, "by_activity": {}}
    r1, r2, _, mask = core.physics_residual_components(
        prediction, controller * model.gain_scale, batch["time_s"],
        batch["mass_kg"], batch["height_m"], cfg["physics"],
        batch["physics_mask"], "planar",
    )
    angular_scale = cfg["physics"]["gravity_m_s2"] / cfg["physics"]["stick_length_m"]
    horizontal_scale = cfg["physics"]["gravity_m_s2"]
    activity_index = batch["activity_vector"].argmax(dim=1)
    angular_by_head, horizontal_by_head, by_activity = [], [], {}
    for index, label in enumerate(labels):
        selected = mask & (activity_index == index)[:, None]
        if not selected.any():
            continue
        angular = functional.smooth_l1_loss(r1[selected] / angular_scale,
                                             torch.zeros_like(r1[selected]))
        horizontal = functional.smooth_l1_loss(r2[selected] / horizontal_scale,
                                                torch.zeros_like(r2[selected]))
        angular_by_head.append(angular)
        horizontal_by_head.append(horizontal)
        by_activity[label] = angular + horizontal
    angular = torch.stack(angular_by_head).mean() if angular_by_head else zero
    horizontal = torch.stack(horizontal_by_head).mean() if horizontal_by_head else zero
    return {"total": float(cfg["training"]["data_weight"]) * data + float(current_weight) * (angular + horizontal),
            "data": data, "angular": angular, "horizontal": horizontal,
            "by_activity": by_activity}


def gradient_norm(loss, parameters):
    import torch

    gradients = torch.autograd.grad(loss, parameters, retain_graph=True, allow_unused=True)
    return sum(g.detach().square().sum() for g in gradients if g is not None).sqrt().item()
