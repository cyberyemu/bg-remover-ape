"""import os
from pathlib import Path
from PIL import Image
from withoutbg import WithoutBG

def main():
    supported_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

    input_folder = Path("input_images")
    output_folder = Path("output_images")

    output_folder.mkdir(exist_ok=True)

    if not input_folder.exists():
        print(f"❌ Folder not found: {input_folder.resolve()}")
        return

    print("🤖 Loading model...")
    model = WithoutBG.opensource()

    image_files = [
        f for f in input_folder.iterdir()
        if f.is_file()
        and f.suffix.lower() in supported_extensions
        and "_bgrm" not in f.stem
    ]

    if not image_files:
        print(f"❌ No images found in {input_folder.resolve()}")
        return

    total = len(image_files)

    for i, image_path in enumerate(image_files, start=1):
        try:
            print(f"[{i}/{total}] Processing {image_path.name}")

            result = model.remove_background(str(image_path))

            # Save transparent PNG
            transparent_file = output_folder / f"{image_path.stem}_bgrm.png"
            result.save(transparent_file)

            # Save white background JPG
            if result.mode != "RGBA":
                result = result.convert("RGBA")

            white_bg = Image.new("RGB", result.size, (255, 255, 255))
            white_bg.paste(result, mask=result.getchannel("A"))

            white_file = output_folder / f"{image_path.stem}_bgrm_white.jpg"
            white_bg.save(white_file, quality=95)

            print(f"✅ Saved: {transparent_file.name}")
            print(f"✅ Saved: {white_file.name}")

        except Exception as e:
            print(f"❌ Failed: {image_path.name}")
            print(f"   {e}")

    print("🎉 All done!")

if __name__ == "__main__":
    main()