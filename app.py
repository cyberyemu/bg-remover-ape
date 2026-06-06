"""
BiRefNet Background Removal — Photoshop-Grade 3-File Batch Exporter
====================================================================
Outputs per image:
  [name]_white_bg.jpg      — Subject on solid white (JPEG q=95)
  [name]_transparent.png   — Isolated subject with alpha (32-bit PNG)
  [name]_mask.png          — Pure B/W alpha mask for Photoshop Channels

Compatible with Python 3.10 – 3.13, Gradio 5.x, PyTorch 2.6+

Usage:
    python app.py
"""

import gc
import shutil
import time
import tempfile
import traceback
import zipfile
import logging
from pathlib import Path
from typing import Generator

import gradio as gr
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms
from transformers import AutoModelForImageSegmentation

# ──────────────────────────────────────────────────────────────────────────────
# Logging
# ──────────────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Device selection  (CPU-safe; uses CUDA/MPS if available)
# ──────────────────────────────────────────────────────────────────────────────
def _pick_device() -> torch.device:
    if torch.cuda.is_available():
        log.info("Using CUDA device.")
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        log.info("Using Apple MPS device.")
        return torch.device("mps")
    log.info("Using CPU device.")
    return torch.device("cpu")


DEVICE = _pick_device()


# ──────────────────────────────────────────────────────────────────────────────
# Model — loaded once at startup
# ──────────────────────────────────────────────────────────────────────────────
MODEL_NAME = "ZhengPeng7/BiRefNet"

log.info("Loading BiRefNet model … (first run downloads ~200 MB)")
_model = AutoModelForImageSegmentation.from_pretrained(
    MODEL_NAME,
    trust_remote_code=True,
)
_model.to(DEVICE)
_model.eval()
log.info("BiRefNet ready.")


# ──────────────────────────────────────────────────────────────────────────────
# Image pre/post-processing helpers
# ──────────────────────────────────────────────────────────────────────────────
_BIREFNET_SIZE = (1024, 1024)

_transform = transforms.Compose(
    [
        transforms.Resize(_BIREFNET_SIZE),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ]
)


def _predict_mask(pil_rgb: Image.Image) -> Image.Image:
    """Run BiRefNet and return a single-channel PIL mask (same size as input)."""
    orig_w, orig_h = pil_rgb.size
    tensor = _transform(pil_rgb).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        preds = _model(tensor)[-1]                      # last decoder output
        mask_t = torch.sigmoid(preds[0, 0])             # (H, W) in [0,1]

    # Resize back to original resolution
    mask_t = F.interpolate(
        mask_t.unsqueeze(0).unsqueeze(0),
        size=(orig_h, orig_w),
        mode="bilinear",
        align_corners=False,
    ).squeeze()

    mask_np = (mask_t.cpu().numpy() * 255).astype(np.uint8)
    return Image.fromarray(mask_np, mode="L")


def _make_three_outputs(
    pil_rgb: Image.Image,
    mask_l: Image.Image,
) -> tuple[Image.Image, Image.Image, Image.Image]:
    """
    Returns:
        white_bg    — RGB flattened on white  (for JPEG save)
        transparent — RGBA with alpha channel (32-bit PNG)
        mask_bw     — 8-bit L mask, soft edges preserved (for Photoshop Channels)
    """
    # Transparent (32-bit RGBA)
    rgba = pil_rgb.convert("RGBA")
    rgba.putalpha(mask_l)

    # White background composite
    white = Image.new("RGB", pil_rgb.size, (255, 255, 255))
    white.paste(rgba, mask=mask_l)

    # Mask — keep raw sigmoid output; grey edges = partial Photoshop selection
    mask_bw = mask_l.copy()

    return white, rgba, mask_bw


# ──────────────────────────────────────────────────────────────────────────────
# Batch processor  (Gradio 5 compatible — no gr.Progress default arg)
# ──────────────────────────────────────────────────────────────────────────────
def process_batch(files: list, progress=gr.Progress()) -> Generator:
    """
    Generator — yields (status_text, zip_path_or_None) after each image.
    The final yield carries the finished ZIP path.
    """
    if not files:
        yield "⚠️  No files uploaded.", None
        return

    total = len(files)
    errors: list[str] = []

    with tempfile.TemporaryDirectory(prefix="birefnet_batch_") as tmp_dir:
        out_dir = Path(tmp_dir) / "output"
        out_dir.mkdir()

        for idx, file_obj in enumerate(files, start=1):
            # Gradio 5 passes file paths as strings
            file_path = file_obj if isinstance(file_obj, str) else str(file_obj)
            stem = Path(file_path).stem

            status = f"⏳  Processing {idx} / {total} — {Path(file_path).name}"
            progress(idx / total, desc=f"Image {idx}/{total}")
            yield status, None

            try:
                img  = Image.open(file_path).convert("RGB")
                mask = _predict_mask(img)
                white_bg, transparent, mask_bw = _make_three_outputs(img, mask)

                white_bg.save(
                    out_dir / f"{stem}_white_bg.jpg",
                    format="JPEG",
                    quality=95,
                    subsampling=0,
                )
                transparent.save(
                    out_dir / f"{stem}_transparent.png",
                    format="PNG",
                    optimize=False,
                )
                mask_bw.save(
                    out_dir / f"{stem}_mask.png",
                    format="PNG",
                    optimize=False,
                )

            except Exception as exc:
                err_msg = (
                    f"[ERROR] {Path(file_path).name}: "
                    f"{type(exc).__name__}: {exc}\n"
                    f"{traceback.format_exc()}\n"
                )
                log.error(err_msg)
                errors.append(err_msg)

            finally:
                for var in ("img", "mask", "white_bg", "transparent", "mask_bw"):
                    if var in locals():
                        del locals()[var]
                gc.collect()
                if DEVICE.type == "cuda":
                    torch.cuda.empty_cache()

        # Write error log into ZIP if any failures occurred
        if errors:
            (out_dir / "_errors.txt").write_text("\n".join(errors), encoding="utf-8")
            log.warning("%d file(s) failed — see _errors.txt in ZIP.", len(errors))

        # Build ZIP inside the temp dir
        zip_inside = Path(tmp_dir) / "birefnet_export.zip"
        with zipfile.ZipFile(zip_inside, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for fpath in sorted(out_dir.iterdir()):
                zf.write(fpath, arcname=fpath.name)

        # Copy ZIP to a stable temp location before the context manager deletes tmp_dir
        final_zip = Path(tempfile.gettempdir()) / f"birefnet_export_{int(time.time())}.zip"
        shutil.copy2(zip_inside, final_zip)

    success = total - len(errors)
    summary = (
        f"✅  Batch complete — {success} / {total} images succeeded"
        + (f", {len(errors)} failed (see _errors.txt inside ZIP)." if errors else ".")
        + "\n\nClick the download button below to save your ZIP."
    )
    yield summary, str(final_zip)


# ──────────────────────────────────────────────────────────────────────────────
# Gradio 5 UI
# ──────────────────────────────────────────────────────────────────────────────
_CSS = """
body { font-family: 'JetBrains Mono', 'Fira Mono', monospace; }
#title  { text-align: center; margin-bottom: 0.25rem; }
#sub    { text-align: center; color: #888; font-size: 0.88rem; margin-bottom: 1.5rem; }
#status { font-family: monospace; font-size: 0.9rem; min-height: 3rem; }
footer  { display: none !important; }
"""

with gr.Blocks(title="BiRefNet Batch Exporter", css=_CSS, theme=gr.themes.Base()) as demo:

    gr.Markdown(
        "# ✂️  BiRefNet — Photoshop-Grade Batch Background Remover",
        elem_id="title",
    )
    gr.Markdown(
        "Upload up to **150+ photos**. Every image produces three export files: "
        "`_white_bg.jpg` · `_transparent.png` · `_mask.png`",
        elem_id="sub",
    )

    with gr.Row():
        with gr.Column(scale=2):
            file_input = gr.Files(
                label="📂  Drop images here (JPG / PNG / WEBP / TIFF …)",
                file_count="multiple",
                file_types=["image"],
                height=220,
            )
            run_btn = gr.Button("🚀  Start Batch", variant="primary", size="lg")

        with gr.Column(scale=1):
            gr.Markdown("### 📦  Output files per image")
            gr.Markdown(
                "| File | Description |\n"
                "|------|-------------|\n"
                "| `_white_bg.jpg` | Subject on white (JPEG 95%) |\n"
                "| `_transparent.png` | RGBA 32-bit PNG |\n"
                "| `_mask.png` | B/W mask for Photoshop Channels |"
            )

    status_box = gr.Textbox(
        label="Batch Progress",
        interactive=False,
        lines=4,
        elem_id="status",
        placeholder="Status will appear here …",
    )

    download_file = gr.File(
        label="⬇️  Download ZIP (appears when batch is complete)",
        interactive=False,
    )

    run_btn.click(
        fn=process_batch,
        inputs=[file_input],
        outputs=[status_box, download_file],
    )

    gr.Markdown(
        "---\n"
        "_Model: [ZhengPeng7/BiRefNet](https://huggingface.co/ZhengPeng7/BiRefNet) · "
        "Runs locally — no data leaves your machine._"
    )


# ──────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        show_error=True,
        inbrowser=True,
    )
