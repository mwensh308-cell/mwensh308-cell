# LAP 61 build

Run everything from the repository root with a Python 3.13 environment that has
`bpy==5.2.6 numpy scipy pillow opencv-python-headless OpenEXR opencolorio fonttools`.

| Step | Command | Makes |
|---|---|---|
| Environment textures | `python cg/texenv.py detail`, `road`, `verge` | `assets/env/tex/` |
| Cloud layer | `python cg/clouds.py` | `assets/env/tex/clouds.exr` |
| Circuit | `python cg/env.py` | `assets/env/env.blend` |
| Car textures | `python cg/car.py tex` | `assets/car/tex/` |
| Cars | `python cg/car.py ANT`, `python cg/car.py RUS` | `assets/car/car_*.blend` |
| Block preview | `python cg/preview.py 1,2,3,4,5,6,7,8` | `work/prev/` |
| Animatic | `python cg/animatic.py` | `out/lap61-animatic-540p.mp4` |
| Final frames | `python cg/render.py SHOT f0:f1` | `out/exr/` (existing frames are skipped, so it resumes) |
| Grade one frame | `python cg/post.py in.exr out.png` | display image |

`race_world.py` and `duel.py` are the supplied data code, unchanged. `cg/track.py` turns them into
road geometry, `cg/shots.py` holds car motion and all eight cameras.

Everything here is procedural and original. Fonts are Saira Extra Condensed and JetBrains Mono (OFL 1.1, licences in `assets/fonts/`).
