import sys, glob, re
from PIL import Image, ImageDraw
import os
def sheet(files, out, cols=5, w=480):
    ims = [Image.open(f).convert('RGB') for f in files]; h = round(w * ims[0].height / ims[0].width); r = -(-len(ims) // cols)
    S = Image.new('RGB', (cols * w, r * h)); d = ImageDraw.Draw(S)
    for i, (f, im) in enumerate(zip(files, ims)):
        x, y = i % cols * w, i // cols * h; S.paste(im.resize((w, h), Image.LANCZOS), (x, y)); n = int(re.findall(r'(\d{4})', os.path.basename(f))[0]); d.text((x + 6, y + 4), '%d  %.2fs' % (n, n / 24), fill=(255, 255, 0))
    S.save(out, quality=88)
if __name__ == '__main__':
    st = int(sys.argv[2]); fs = [f for f in sorted(glob.glob(sys.argv[1])) if int(re.findall(r'(\d{4})', os.path.basename(f))[0]) % st == 0]; sheet(fs, sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 5)
