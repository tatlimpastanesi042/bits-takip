import subprocess
import os

input_video = r"C:\Users\Hp\Desktop\video.mp4"
output_video = r"C:\Users\Hp\Desktop\Hidayet_Adiguzel_Tanitim.mp4"

if not os.path.exists(input_video):
    print(f"Hata: {input_video} bulunamadı!")
    exit(1)

print("Video en güvenli yöntemle işleniyor...")

# Simplified ffmpeg command avoiding complex font path escaping issues on Windows
# We will use default system font rendering if possible, or add text cleanly.
cmd = [
    "ffmpeg", "-y",
    "-i", input_video,
    "-vf", "drawtext=text='Tatlim Unlu Mamuller - Hidayet Adiguzel (0531 251 38 40)':fontcolor=yellow:fontsize=32:x=(w-text_w)/2:y=h-80:box=1:boxcolor=black@0.5:boxborderw=10",
    "-codec:a", "copy",
    output_video
]

result = subprocess.run(cmd, capture_output=True, text=True)

if result.returncode == 0:
    print(f"BAŞARILI! Yeni video masaüstüne kaydedildi: {output_video}")
else:
    print("FFmpeg çıkış kodu sıfırdan farklı. Hata detayı:")
    print(result.stderr)
