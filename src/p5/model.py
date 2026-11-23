"""1D ResNet for 12-lead ECG (pre-registration v1.0 section 7: one architecture family).

The exact architecture comes from ``configs/pipeline_v1.0.json`` (model block);
only ``base_width`` is searched. Output: logits for the five classes.
"""

from __future__ import annotations

import torch
from torch import nn


class ResBlock1d(nn.Module):
    def __init__(self, c_in: int, c_out: int, kernel: int, stride: int):
        super().__init__()
        pad = kernel // 2
        self.conv1 = nn.Conv1d(c_in, c_out, kernel, stride=stride, padding=pad, bias=False)
        self.bn1 = nn.BatchNorm1d(c_out)
        self.conv2 = nn.Conv1d(c_out, c_out, kernel, stride=1, padding=pad, bias=False)
        self.bn2 = nn.BatchNorm1d(c_out)
        self.act = nn.ReLU(inplace=True)
        self.short = None
        if stride != 1 or c_in != c_out:
            self.short = nn.Sequential(nn.Conv1d(c_in, c_out, 1, stride=stride, bias=False), nn.BatchNorm1d(c_out))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        idt = x if self.short is None else self.short(x)
        y = self.act(self.bn1(self.conv1(x)))
        y = self.bn2(self.conv2(y))
        return self.act(y + idt)


class ResNet1d(nn.Module):
    def __init__(self, model_cfg: dict, base_width: int):
        super().__init__()
        if model_cfg["family"] != "resnet1d":
            raise ValueError("only the resnet1d family is registered")
        st = model_cfg["stem"]
        k = model_cfg["block_kernel"]
        self.stem = nn.Sequential(
            nn.Conv1d(model_cfg["in_channels"], base_width, st["kernel"], stride=st["stride"],
                      padding=st["kernel"] // 2, bias=False),
            nn.BatchNorm1d(base_width),
            nn.ReLU(inplace=True),
        )
        layers, c = [], base_width
        for stage in model_cfg["stages"]:
            c_out = base_width * stage["width_mult"]
            for b in range(stage["blocks"]):
                layers.append(ResBlock1d(c, c_out, k, stage["stride"] if b == 0 else 1))
                c = c_out
        self.body = nn.Sequential(*layers)
        self.drop = nn.Dropout(model_cfg["head_dropout"])
        self.head = nn.Linear(c, model_cfg["n_classes"])

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # global average pooling as a plain mean: deterministic on GPU (AdaptiveAvgPool1d backward is not)
        z = self.body(self.stem(x)).mean(dim=-1)
        return self.head(self.drop(z))
