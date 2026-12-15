# Band 11 watch faces

Custom faces for the Huawei Band 11 (HWHD14, 286 x 482), built on Linux and installed with HuaSideload.

## Install-ready faces (`faces/`)

| File | Face |
|---|---|
| `Neofetch.hwt` | Arch neofetch terminal, blinking cursor |
| `Neofetch_Animated.hwt` | the same with a real animation (title on the band: "Neofetch Anim 2") |
| `Depth_Astronaut.hwt` | iOS-style clock behind the subject of a photo |
| `Meadow.hwt` | GBA-style pixel meadow, version 1 |
| `Meadow_Life.hwt` | the meadow by hour, moon and weather: rain, campfire, fireflies, AOD props |

`faces/tests/` holds the test faces: `Stack_Mint_Test` (first face) and the lab faces
(`Lab_Values`, `Lab_Anim`, `Lab_Anim_Settings`, `Lab_Hours`) that found what the band supports.

## Scripts

| Script | Builds |
|---|---|
| `neofetch.py [--anim]` | Neofetch / Neofetch Animated |
| `depth_astronaut.py PHOTO OUT_DIR ...` | Depth Astronaut (photo in `photos/`) |
| `meadow.py` | Meadow v1 (also the shared pixel font and helpers) |
| `meadow_life.py` | Meadow Life |
| `rainy_window.py` | Rainy Window design mockups (on hold) -> `designs/rainy_window/` |
| `lab_*.py` | the lab test faces |
| `build_stack.py` | shared builder (packaging, previews); run alone it builds Stack Mint |

Builds go to `build/<name>/` (safe to delete). Run with `python3 -I script.py`.

## Before sending a face

```
python3 -I check_face.py path/to/face.hwt
```

Checks Huawei's required fields, images, equal frame counts in value-switched animations, value codes,
image memory (Huawei's count; 7.9 MB is known to work) and AOD lit pixels.

Library: `hwface.py` (watchface.bin), `pb.py` (protobuf), `simulate.py` (preview),
`template_watch2.proto` (Huawei's schema, from Theme Studio), `check/` (checker data).
