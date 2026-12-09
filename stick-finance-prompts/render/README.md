# Rann videyo stick-figure yo

Kòd sa a desen 20 videyo yo ak Python (Pillow) epi li ankode yo ak ffmpeg. Li pa sèvi ak okenn AI.

- `engine.py`: stick figure yo, pyès, bokal ak lòt objè yo
- `videos.py`: sèn chak videyo (1–20)
- `music.py`: mizik dous ki jenere ak numpy, san okenn son ki gen copyright
- `render.py`: tit, de oswa twa pati, fraz final 3 segonn, epi ekspòtasyon MP4

```bash
python3 render.py                      # tout 20 videyo, 9:16 + 16:9
python3 render.py 4 7 --fmt 9x16       # sèlman kèk videyo / yon fòma
python3 render.py 4 --still 10 30      # imaj PNG tès nan 10 s ak 30 s
```

Videyo yo ale nan `../videos/`, ak non tankou `01_9x16.mp4` oswa `01_16x9.mp4`. Chak videyo dire 48 s: 2.5 s tit, 42.5 s istwa, 3 s fraz final. Yo fèt an 24 fps.
