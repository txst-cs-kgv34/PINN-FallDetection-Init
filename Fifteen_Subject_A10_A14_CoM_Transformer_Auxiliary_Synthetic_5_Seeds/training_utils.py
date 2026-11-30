from __future__ import annotations
import argparse
import hashlib
import json
import shutil
import time
from collections import Counter
from pathlib import Path
from typing import Any, Sequence
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader
import detector_core as core
from model import CoMTemporalTransformer

def parse_int_list(values: Sequence[str] | None) -> list[int] | None:
    if not values:
        return None
    result: list[int] = []
    for value in values:
        result.extend((int(item) for item in value.split(',') if item.strip()))
    return result

def build_model(config: dict[str, Any]) -> CoMTemporalTransformer:
    return CoMTemporalTransformer(window_length=int(config['window_length']), d_model=int(config['d_model']), nhead=int(config['nhead']), num_layers=int(config['num_transformer_layers']), dim_feedforward=int(config['dim_feedforward']), dropout=float(config['dropout']))

def model_hash(model: torch.nn.Module) -> str:
    digest = hashlib.sha256()
    for name, value in sorted(model.state_dict().items()):
        digest.update(name.encode('utf-8'))
        digest.update(value.detach().cpu().numpy().tobytes())
    return digest.hexdigest()

def make_dataset(rows, config, scaler, training: bool) -> core.TrajectoryWindowDataset:
    return core.TrajectoryWindowDataset(rows, Path(config['data_root']), scaler, int(config['window_length']), int(config['adl_stride']), training, int(config['max_train_adl_windows_per_trial']) if training else None)

@torch.no_grad()
def evaluate(model: torch.nn.Module, loader: DataLoader, device: torch.device) -> tuple[float, pd.DataFrame]:
    model.eval()
    logits_all = []
    labels_all = []
    metadata_all = []
    for features, masks, labels, metadata in loader:
        logits_all.append(model(features.to(device), masks.to(device)).cpu())
        labels_all.append(labels.cpu())
        metadata_all.extend(metadata)
    logits = torch.cat(logits_all)
    labels = torch.cat(labels_all)
    loss = float(torch.nn.functional.binary_cross_entropy_with_logits(logits, labels).item())
    return (loss, core.prediction_frame(torch.sigmoid(logits).numpy(), labels.numpy().astype(int), metadata_all))

def plot_history(frame: pd.DataFrame, path: Path) -> None:
    figure, axis = plt.subplots(figsize=(7, 4.2))
    axis.plot(frame['epoch'], frame['train_loss'], label='training')
    axis.plot(frame['epoch'], frame['validation_loss'], label='validation')
    axis.set(xlabel='Epoch', ylabel='Binary cross-entropy', title='Training history')
    axis.grid(alpha=0.25)
    axis.legend()
    figure.tight_layout()
    figure.savefig(path, dpi=180)
    plt.close(figure)
