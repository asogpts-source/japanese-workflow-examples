"""Render a public, silent Japanese mini-lesson. Inputs are plain data."""
import functools, json, os, shutil, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
data = json.loads(Path(__file__).with_name('current.json').read_text(encoding='utf-8'))
slides = data['slides']
if not 4 <= len(slides) <= 9:
    raise ValueError('Use 4 to 9 slides')
font_path = os.getenv('LESSON_FONT', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
@functools.lru_cache(None)
def font(n):
    return ImageFont.truetype(font_path, n)
navy, mint, coral = '#071338', '#11EBC4', '#FF967A'
def frame(index, reveal):
    title, before, after, verdict, reason, tip, warn = slides[index]
    image = Image.new('RGB', (1080,1920), navy)
    pen = ImageDraw.Draw(image)
    def label(x,y,value,size,color='white',width=820):
        if not isinstance(value,str) or len(value)>70 or not value.isprintable():
            raise ValueError('Single printable line required')
        while size>=36 and pen.textlength(value,font(size))>width:
            size -= 1
        if size<36:
            raise ValueError('Line too long: '+value)
        pen.text((x,y),value,font=font(size),fill=color,anchor='lm')
    accent = coral if warn else mint
    label(82,178,'しごと道具研究所',44,mint)
    label(740,178,f'{index+1:02} / {len(slides):02}',38)
    pen.rounded_rectangle((80,246,916,257),5,'#273763')
    pen.rounded_rectangle((80,246,80+int(836*(index+1)/len(slides)),257),5,mint)
    label(80,393,title,81)
    pen.rounded_rectangle((78,536,923,1080),36,'#F6FAFF')
    for j, (caption, val) in enumerate(zip(data['labels'],[before,after],strict=True)):
        y=635+250*j
        label(138,y,caption,39,'#445776',720)
        label(138,y+96,val,78,navy,720)
    pen.line((134,814,866,814),fill='#CFD8EB',width=3)
    label(80,1200,verdict if reveal else 'どう判定する？',70,accent)
    if reveal:
        label(80,1350,reason,49)
        label(80,1445,tip,49)
    label(80,1610,data['topic']+'   /   架空データ',36,'#B2C4DF')
    return image
frames=[(frame(k,False),frame(k,True)) for k in range(len(slides))]
grid=Image.new('RGB',(216*len(slides),384))
encoder=os.getenv('FFMPEG','ffmpeg')
args=[encoder,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','5','-i','-','-vf','fps=25','-c:v','libx264','-threads','2','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart','lesson.mp4']
with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
    for i,pair in enumerate(frames):
        grid.paste(pair[1].resize((216,384)),(216*i,0))
        for image,count in zip(pair,(5,23)):
            raw=image.tobytes()
            for _ in range(count):
                proc.stdin.write(raw)
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError('Encoding failed')
grid.save('preview.jpg',quality=95)
subprocess.run([encoder,'-v','error','-xerror','-i','lesson.mp4','-f','null','-'],check=True)
print('Verified',len(slides),'scenes,',round(len(slides)*5.6,1),'seconds')
