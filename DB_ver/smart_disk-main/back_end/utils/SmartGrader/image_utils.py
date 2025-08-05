# back_end/utils/image_utils.py

from PIL import Image, ImageDraw
from io import BytesIO
import base64

def merge_images(image1_bytes, image2_bytes, line_color=(0, 255, 0), line_width=10):
    """
    拼接两张图片，并在中间加一条高对比度分隔线，返回Base64字符串
    """
    img1 = Image.open(BytesIO(image1_bytes))
    img2 = Image.open(BytesIO(image2_bytes))

    if img1.height != img2.height:
        max_height = max(img1.height, img2.height)
        img1 = img1.resize((int(img1.width * max_height / img1.height), max_height))
        img2 = img2.resize((int(img2.width * max_height / img2.height), max_height))

    new_width = img1.width + img2.width + line_width
    new_height = max(img1.height, img2.height)
    new_image = Image.new('RGB', (new_width, new_height), (255, 255, 255))

    new_image.paste(img1, (0, 0))

    draw = ImageDraw.Draw(new_image)
    line_x_start = img1.width
    draw.rectangle([(line_x_start, 0), (line_x_start + line_width - 1, new_height)], fill=line_color)

    new_image.paste(img2, (img1.width + line_width, 0))

    new_image.show()

    buffer = BytesIO()
    new_image.save(buffer, format='JPEG')
    merged_image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    return merged_image_base64
