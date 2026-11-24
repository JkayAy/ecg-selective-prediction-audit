"""One-off GPU determinism check: same seed twice on CUDA must give identical weights and logits."""
import json, sys, numpy as np, torch
sys.path.insert(0, "src")
from p5.config import load_config
from p5.splits import Split
from p5 import train as T
cfg = load_config()
rng = np.random.default_rng(0)
def mk(n, s):
    r = np.random.default_rng(s); y = r.integers(0, 5, n)
    t = np.arange(1000) / 100.0
    x = np.stack([np.sin(2*np.pi*(0.8+0.5*y[i])*t)[None,:] + 0.8*r.normal(size=(12,1000)) for i in range(n)]).astype(np.float32)
    x = (x - x.mean(-1, keepdims=True)) / x.std(-1, keepdims=True)
    return Split("s", x, y.astype(np.int64), np.arange(n).astype(str), np.arange(n).astype(str))
tr, tu = mk(512, 1), mk(256, 2)
hp = {"lr": 1e-3, "weight_decay": 1e-4, "base_width": 48}
out = []
for rep in range(2):
    r = T.train_model(cfg, hp, 0, tr, tu, "cuda", max_epochs=3)
    m = T.load_model(cfg, hp, r.state, "cuda")
    out.append((r.state, T.predict_logits(m, tu.x, "cuda"), r.history))
same_w = all(torch.equal(out[0][0][k], out[1][0][k]) for k in out[0][0])
same_l = np.array_equal(out[0][1], out[1][1])
print(json.dumps({"identical_weights": same_w, "identical_logits": same_l,
                  "hist": [h["tune_log_loss"] for h in out[0][2]], "torch": torch.__version__,
                  "gpu": torch.cuda.get_device_name(0)}))
