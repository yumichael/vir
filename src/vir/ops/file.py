from os import PathLike


def upscale_image(image_path: str | PathLike[str], scale_factor: int, output_path: str | PathLike[str]) -> None:
    from PIL import Image

    with Image.open(image_path) as img:
        w, h = img.size
        upscaled = img.resize((w * scale_factor, h * scale_factor), Image.Resampling.NEAREST)
        upscaled.save(output_path)
