from pathlib import Path

from PIL import Image
from withoutbg import WithoutBG

print("🤖 Loading AI model...")
model = WithoutBG.opensource()
print("✅ Model loaded.")


def process_image(image_path, output_folder):
    image_path = Path(image_path)
    output_folder = Path(output_folder)

    output_folder.mkdir(exist_ok=True)

    result = model.remove_background(str(image_path))

    # Transparent PNG
    transparent_file = output_folder / f"{image_path.stem}_bgrm.png"
    result.save(transparent_file)

    # White background JPG
    if result.mode != "RGBA":
        result = result.convert("RGBA")

    white_bg = Image.new("RGB", result.size, (255, 255, 255))
    white_bg.paste(result, mask=result.getchannel("A"))

    white_file = output_folder / f"{image_path.stem}_bgrm_white.jpg"
    white_bg.save(white_file, quality=95)

    return {
        "original": str(image_path),
        "transparent": str(transparent_file),
        "white": str(white_file),
    }