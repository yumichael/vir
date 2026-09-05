def upscale_image(image_path, scale_factor, output_path):
    from PIL import Image

    with Image.open(image_path) as img:
        w, h = img.size
        upscaled = img.resize((w * scale_factor, h * scale_factor), Image.NEAREST)
        upscaled.save(output_path)
