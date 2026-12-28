"""Training, hyperparameter search, ensembles and temperature scaling.

Pre-registration v1.0 section 7. Data roles: train = PTB-XL folds 1-7, tune =
fold 8 (early stopping, search selection, temperature), rulefit = fold 9 (scores
only, written for the rules). Nothing here touches fold 10 or Chapman.

Stages (each is one logged run):

    # 20-config random search, one model per config (training seed 1000)
    PYTHONPATH=src python3 -m p5.train search
    # ensemble A (seeds 0-4) with the selected configuration, temperature on fold 8,
    # fold-8 and fold-9 member logits and fold-9 ensemble scores saved
    PYTHONPATH=src python3 -m p5.train ensemble --set A --search-run runs/<search id>

``--smoke`` caps epochs and marks the run as a smoke test (never confirmatory).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from dataclasses import dataclass
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np  # noqa: E402
import torch  # noqa: E402
from scipy.optimize import minimize_scalar  # noqa: E402
from torch import nn  # noqa: E402

from . import runlog  # noqa: E402
from .config import PipelineConfig, load_config  # noqa: E402
from .model import ResNet1d  # noqa: E402
from .splits import ARRAY_DIR, Split, load_split  # noqa: E402

TRAIN, TUNE, RULEFIT = "ptbxl_train", "ptbxl_tune", "ptbxl_rulefit"


# ------------------------------------------------------------------ utilities

def set_determinism(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed % (2**32))
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False


def log_softmax_np(z: np.ndarray) -> np.ndarray:
    m = z.max(axis=1, keepdims=True)
    return z - m - np.log(np.exp(z - m).sum(axis=1, keepdims=True))


def softmax_np(z: np.ndarray) -> np.ndarray:
    return np.exp(log_softmax_np(z))


def log_loss(p: np.ndarray, y: np.ndarray, eps: float = 1e-12) -> float:
    return float(-np.mean(np.log(np.clip(p[np.arange(len(y)), y], eps, 1.0))))


# ------------------------------------------------------------------ search space

def sample_configs(cfg: PipelineConfig) -> list[dict]:
    s = cfg["search"]
    rng = np.random.default_rng(s["sampler_seed"])
    out = []
    for i in range(s["n_configs"]):
        hp = {"trial": i}
        for name in sorted(s["space"]):
            d = s["space"][name]
            if d["dist"] == "log_uniform":
                hp[name] = float(math.exp(rng.uniform(math.log(d["low"]), math.log(d["high"]))))
            elif d["dist"] == "choice":
                hp[name] = d["values"][int(rng.integers(len(d["values"])))]
            else:
                raise ValueError(f"unknown distribution {d['dist']}")
        out.append(hp)
    return out


# ------------------------------------------------------------------ training

@dataclass
class TrainResult:
    state: dict
    history: list[dict]
    best_epoch: int
    best_tune_log_loss: float


def predict_logits(model: nn.Module, x: np.ndarray, device: str, batch: int = 512) -> np.ndarray:
    model.eval()
    outs = []
    with torch.no_grad():
        for i in range(0, len(x), batch):
            xb = torch.from_numpy(np.ascontiguousarray(x[i:i + batch])).to(device)
            outs.append(model(xb).double().cpu().numpy())
    return np.concatenate(outs) if outs else np.zeros((0, 5))


def class_weights(y: np.ndarray, k: int = 5) -> np.ndarray:
    """w_k = N / (K * n_k) (sensitivity config, classweighted variant)."""
    n = np.bincount(y, minlength=k).astype(float)
    if (n == 0).any():
        raise ValueError("a class has no training records")
    return len(y) / (k * n)


def train_model(cfg: PipelineConfig, hp: dict, seed: int, train: Split, tune: Split, device: str,
                max_epochs: int | None = None, weights: np.ndarray | None = None) -> TrainResult:
    tc = cfg["training"]
    set_determinism(seed)
    model = ResNet1d(cfg["model"], int(hp["base_width"])).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=hp["lr"], weight_decay=hp["weight_decay"],
                            betas=tuple(tc["betas"]))
    loss_fn = nn.CrossEntropyLoss(weight=None if weights is None else torch.tensor(weights, dtype=torch.float32, device=device))
    gen = torch.Generator().manual_seed(seed)
    n, bs = len(train), int(tc["batch_size"])
    epochs = int(max_epochs if max_epochs is not None else tc["max_epochs"])
    patience = int(tc["early_stopping"]["patience"])
    best, best_state, best_epoch, waited, hist = math.inf, None, -1, 0, []
    for epoch in range(epochs):
        model.train()
        perm = torch.randperm(n, generator=gen).numpy()
        tot, cnt = 0.0, 0
        for i in range(0, n, bs):
            idx = np.sort(perm[i:i + bs])
            if len(idx) < 2:  # BatchNorm needs >1 sample
                continue
            xb = torch.from_numpy(train.x[idx]).to(device)
            yb = torch.from_numpy(train.y[idx]).to(device)
            opt.zero_grad(set_to_none=True)
            loss = loss_fn(model(xb), yb)
            loss.backward()
            opt.step()
            tot += loss.item() * len(idx)
            cnt += len(idx)
        tl = log_loss(softmax_np(predict_logits(model, tune.x, device)), tune.y)
        hist.append({"epoch": epoch, "train_loss": tot / max(cnt, 1), "tune_log_loss": tl})
        if tl < best - 1e-9:
            best, best_epoch, waited = tl, epoch, 0
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            waited += 1
            if waited >= patience:
                break
    return TrainResult(best_state, hist, best_epoch, best)


def load_model(cfg: PipelineConfig, hp: dict, state: dict, device: str) -> nn.Module:
    m = ResNet1d(cfg["model"], int(hp["base_width"]))
    m.load_state_dict(state)
    return m.to(device)


# ------------------------------------------------------------------ temperature and ensemble

def ensemble_proba(member_logits: list[np.ndarray], t: float) -> np.ndarray:
    """Mean over members of softmax(z_m / T)."""
    return np.mean([softmax_np(z / t) for z in member_logits], axis=0)


def fit_temperature(member_logits: list[np.ndarray], y: np.ndarray, log_t_bounds: tuple[float, float]) -> float:
    def nll(log_t: float) -> float:
        return log_loss(ensemble_proba(member_logits, math.exp(log_t)), y)
    r = minimize_scalar(nll, bounds=log_t_bounds, method="bounded", options={"xatol": 1e-6})
    if not r.success:
        raise RuntimeError(f"temperature fit failed: {r.message}")
    lt = float(r.x)
    if min(abs(lt - log_t_bounds[0]), abs(lt - log_t_bounds[1])) < 1e-3:
        raise RuntimeError(f"temperature at search bound (log T = {lt:.3f}); widen bounds as a logged deviation")
    return math.exp(lt)


def mutual_information(member_logits: list[np.ndarray], t: float) -> np.ndarray:
    ps = [softmax_np(z / t) for z in member_logits]
    pm = np.mean(ps, axis=0)
    ent = lambda p: -np.sum(p * np.log(np.clip(p, 1e-12, 1.0)), axis=1)  # noqa: E731
    return ent(pm) - np.mean([ent(p) for p in ps], axis=0)


# ------------------------------------------------------------------ stages

def check_upstream_run(run_dir: Path, cfg: PipelineConfig, smoke_ok: bool) -> dict:
    """An upstream run must have finished ok, with the same config, and not be a smoke test (unless this one is)."""
    rec = json.loads((run_dir / "run.json").read_text())
    if rec.get("status") != "ok":
        raise RuntimeError(f"upstream run {run_dir.name} status is {rec.get('status')}")
    if rec.get("config_sha256") != cfg.file_sha256:
        raise RuntimeError(f"upstream run {run_dir.name} used a different config")
    if rec.get("smoke") and not smoke_ok:
        raise RuntimeError(f"upstream run {run_dir.name} is a smoke test; not usable for a confirmatory run")
    return rec


def _device(req: str) -> str:
    if req == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    return req


def variant_train(a, train: Split) -> tuple[Split, np.ndarray | None, dict]:
    """Apply a section-10 training variant (configs/sensitivity_v1.0.json). Primary: unchanged."""
    if a.variant == "primary":
        return train, None, {}
    if a.variant == "classweighted":
        w = class_weights(train.y)
        return train, w, {"class_weights": w.tolist()}
    if a.variant == "validated":
        import io
        import zipfile

        import pandas as pd
        if not a.ptbxl_zip:
            raise SystemExit("--ptbxl-zip is needed for the validated variant")
        with zipfile.ZipFile(a.ptbxl_zip) as zf:
            name = next(m for m in zf.namelist() if m.endswith("ptbxl_database.csv"))
            db = pd.read_csv(io.BytesIO(zf.read(name)))
        ok = set(db.loc[db["validated_by_human"].astype(bool), "ecg_id"].astype(int).astype(str))
        keep = np.array([r in ok for r in train.record_id.astype(str)])
        sub = Split(train.name + "_validated", train.x[keep], train.y[keep], train.record_id[keep], train.patient_id[keep])
        return sub, None, {"n_train_before": int(len(train)), "n_train_validated": int(keep.sum())}
    raise ValueError(a.variant)


def stage_search(cfg: PipelineConfig, a, run) -> dict:
    train, tune = load_split(TRAIN, a.array_dir), load_split(TUNE, a.array_dir)
    train, w, vinfo = variant_train(a, train)
    run.record["variant"] = {"name": a.variant, **vinfo}
    seed = int(cfg["search"]["trial_training_seed"])
    results = []
    for hp in sample_configs(cfg):
        r = train_model(cfg, hp, seed, train, tune, a.device, a.max_epochs, w)
        results.append({**hp, "best_epoch": r.best_epoch, "tune_log_loss": r.best_tune_log_loss,
                        "epochs_run": len(r.history)})
        print(json.dumps(results[-1]), flush=True)
    best = min(results, key=lambda d: (d["tune_log_loss"], d["trial"]))
    out = {"trials": results, "selected": {k: best[k] for k in ("trial", "lr", "weight_decay", "base_width")},
           "selection_rule": cfg["search"]["selection"], "variant": a.variant}
    f = run.dir / "search_results.json"
    f.write_text(json.dumps(out, indent=2))
    return {"outputs": [f], "summary": out["selected"]}


def stage_ensemble(cfg: PipelineConfig, a, run) -> dict:
    sr = json.loads((Path(a.search_run) / "search_results.json").read_text())
    sel = sr["selected"]
    check_upstream_run(Path(a.search_run), cfg, a.smoke)
    if sr.get("variant", "primary") != a.variant:
        raise RuntimeError(f"search run variant {sr.get('variant', 'primary')} != {a.variant}")
    seeds = cfg["ensembles"][a.set]["seeds"]
    train, tune, rf = (load_split(s, a.array_dir) for s in (TRAIN, TUNE, RULEFIT))
    train, w, vinfo = variant_train(a, train)
    run.record["variant"] = {"name": a.variant, **vinfo}
    ck, pr = run.dir / "checkpoints", run.dir / "predictions"
    ck.mkdir(exist_ok=True)
    pr.mkdir(exist_ok=True)
    tune_logits, rf_logits, members, outputs = [], [], [], []
    for s in seeds:
        r = train_model(cfg, sel, int(s), train, tune, a.device, a.max_epochs, w)
        f = ck / f"member_seed{s}.pt"
        torch.save({"state": r.state, "hp": sel, "seed": int(s)}, f)
        model = load_model(cfg, sel, r.state, a.device)
        tune_logits.append(predict_logits(model, tune.x, a.device))
        rf_logits.append(predict_logits(model, rf.x, a.device))
        members.append({"seed": int(s), "best_epoch": r.best_epoch, "tune_log_loss": r.best_tune_log_loss,
                        "epochs_run": len(r.history), "checkpoint": str(f.relative_to(run.dir))})
        outputs.append(f)
        print(json.dumps(members[-1]), flush=True)
    tb = tuple(cfg["temperature"]["search"]["log_t_bounds"])
    t = fit_temperature(tune_logits, tune.y, tb)
    p9 = ensemble_proba(rf_logits, t)
    p8 = ensemble_proba(tune_logits, t)
    np.savez(pr / "logits.npz", tune=np.stack(tune_logits), rulefit=np.stack(rf_logits),
             tune_y=tune.y, rulefit_y=rf.y)
    outputs.append(pr / "logits.npz")
    scores = pr / "fold9_scores.csv"
    pred = p9.argmax(axis=1)
    mi = mutual_information(rf_logits, t)
    single = softmax_np(rf_logits[0]).max(axis=1)
    with open(scores, "w", encoding="utf-8") as fh:
        fh.write("record_id,patient_id,y,pred,score,correct,mi,single_msp_seed0\n")
        for i in range(len(rf)):
            fh.write(f"{rf.record_id[i]},{rf.patient_id[i]},{int(rf.y[i])},{int(pred[i])},{p9[i].max():.17g},"
                     f"{int(pred[i] == rf.y[i])},{mi[i]:.17g},{single[i]:.17g}\n")
    outputs.append(scores)
    summary = {"set": a.set, "variant": a.variant, "selected_hp": sel, "temperature": t, "members": members,
               "fold8_log_loss_tempered": log_loss(p8, tune.y),
               "fold8_log_loss_untempered": log_loss(ensemble_proba(tune_logits, 1.0), tune.y),
               "fold9_error_rate": float(np.mean(pred != rf.y)), "fold9_n": int(len(rf))}
    (run.dir / "ensemble_summary.json").write_text(json.dumps(summary, indent=2))
    outputs.append(run.dir / "ensemble_summary.json")
    return {"outputs": outputs, "summary": summary}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=["search", "ensemble"])
    ap.add_argument("--set", choices=["A", "B"], default="A")
    ap.add_argument("--search-run")
    ap.add_argument("--variant", choices=["primary", "classweighted", "validated"], default="primary",
                    help="section-10 training variant (configs/sensitivity_v1.0.json)")
    ap.add_argument("--ptbxl-zip", help="validated variant: reads validated_by_human from ptbxl_database.csv")
    ap.add_argument("--config")
    ap.add_argument("--array-dir", default=str(ARRAY_DIR))
    ap.add_argument("--device", default="auto")
    ap.add_argument("--smoke", action="store_true", help="cap epochs; run is a smoke test, never confirmatory")
    ap.add_argument("--max-epochs", type=int, default=None)
    ap.add_argument("--runs-dir", default=None)
    ap.add_argument("--logs-dir", default=None)
    a = ap.parse_args(argv)
    if a.max_epochs is not None and not a.smoke:
        ap.error("--max-epochs is only allowed with --smoke")
    if a.stage == "ensemble" and not a.search_run:
        ap.error("--search-run is required for the ensemble stage")
    if a.variant != "primary" and a.set != "A":
        ap.error("variants are trained as one ensemble with seeds 0-4 (--set A)")
    a.device = _device(a.device)
    cfg = load_config(a.config)
    if not a.smoke:
        from .config import verify_pinned_inputs
        verify_pinned_inputs(cfg)
    kw = {k: v for k, v in (("runs_dir", a.runs_dir), ("logs_dir", a.logs_dir)) if v}
    run = runlog.start_run(f"p5.train.{a.stage}", argv=sys.argv if argv is None else argv,
                           input_files=[cfg.path] + [Path(a.array_dir) / f"{s}.npz" for s in (TRAIN, TUNE, RULEFIT)]
                           + ([Path(a.search_run) / "search_results.json", Path(a.search_run) / "run.json"]
                              if a.search_run else [])
                           + ([Path(a.ptbxl_zip)] if a.variant == "validated" and a.ptbxl_zip else [])
                           + [cfg.path.parent / "sensitivity_v1.0.json"],
                           seed=None, **kw)
    run.record.update({"config_sha256": cfg.file_sha256, "smoke": bool(a.smoke), "device": a.device,
                       "torch": torch.__version__})
    try:
        res = (stage_search if a.stage == "search" else stage_ensemble)(cfg, a, run)
        run.record["summary"] = res["summary"]
        run.finish("ok", outputs=res["outputs"])
    except BaseException as exc:
        run.finish("failed", error=repr(exc))
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
