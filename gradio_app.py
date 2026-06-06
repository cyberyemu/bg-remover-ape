import shutil
import zipfile
from pathlib import Path

import gradio as gr

from processor import process_image

OUTPUT_DIR = Path("gradio_outputs")
OUTPUT_DIR.mkdir(exist_ok=True)


def process_batch(files, progress=gr.Progress()):

    if not files:
        return None, [], None, "No files selected."

    shutil.rmtree(OUTPUT_DIR, ignore_errors=True)
    OUTPUT_DIR.mkdir(exist_ok=True)

    comparisons = []
    gallery = []

    total = len(files)

    for i, file in enumerate(files):

        progress(
            (i + 1) / total,
            desc=f"Processing {Path(file).name}"
        )

        result = process_image(file, OUTPUT_DIR)

        comparisons.append(
            [
                result["original"],
                result["white"]
            ]
        )

        gallery.append(result["white"])

    zip_file = OUTPUT_DIR / "results.zip"

    with zipfile.ZipFile(zip_file, "w") as z:

        for file in OUTPUT_DIR.glob("*"):

            if file.is_file() and file.name != "results.zip":

                z.write(
                    file,
                    arcname=file.name
                )

    first_compare = comparisons[0] if comparisons else None

    return (
        first_compare,
        gallery,
        str(zip_file),
        f"✅ Finished {total} images"
    )


css = """
body {
    background: #0f1117;
}

.gradio-container {
    max-width: 1600px !important;
}

footer {
    display:none !important;
}

.hero {
    text-align:center;
    padding:20px;
}

.hero h1 {
    font-size:52px;
    margin-bottom:10px;
}

.hero p {
    font-size:18px;
    opacity:.8;
}

.panel {
    border-radius:20px;
}

.gr-button-primary {
    height:60px;
    font-size:20px;
}

.gallery {
    min-height:500px;
}
"""


with gr.Blocks(
    theme=gr.themes.Base(),
    css=css,
    title="AI Background Remover"
) as demo:

    gr.HTML("""
    <div class="hero">
        <h1>✨ AI Background Remover</h1>
        <p>Local • Private • Batch Processing</p>
    </div>
    """)

    with gr.Row():

        uploads = gr.File(
            label="📂 Drop Images or Folder",
            file_count="multiple",
            type="filepath",
            height=250
        )

    run_btn = gr.Button(
        "🚀 Process Images",
        variant="primary"
    )

    status = gr.Textbox(
        label="Status",
        interactive=False
    )

    gr.Markdown("## Before / After")

    compare = gr.ImageSlider(
        label="Comparison",
        type="filepath"
    )

    gr.Markdown("## Processed Images")

    gallery = gr.Gallery(
        label="Results",
        columns=4,
        height=600
    )

    download_zip = gr.File(
        label="📦 Download ZIP"
    )

    run_btn.click(
        fn=process_batch,
        inputs=uploads,
        outputs=[
            compare,
            gallery,
            download_zip,
            status
        ]
    )

demo.launch(
    inbrowser=True,
    show_error=True
)