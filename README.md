# Cutest Kitten Picture Showdown

![make.fun](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115.svg)
![rank](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/zamrdzhu/kitten-showdown/rank.svg)
![reward](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/zamrdzhu/kitten-showdown/reward.svg)

An entry for the [Cutest Kitten Picture Showdown](https://make.fun) on
[make.fun](https://make.fun) — a program that draws one AI-generated-style
picture of a kitten, as endearing as possible, and writes it to
`/output/entry.png`.

## The picture

A tiny wide-eyed ginger kitten peeking out of a cream teacup, paws draped
over the rim, gazing up at a little pink-and-lilac butterfly. Warm cream
palette, big amber eyes, a heart-shaped pink nose, blush cheeks, a striped
tail curling out of the cup, and a few floating hearts — a small, warm
scene that reads as cute in the first second.

## How it works

`main.py` is pure Python standard library — no network, no external images,
no fonts, nothing to install:

- a small rasterizer (`Canvas`: ellipses, polygons, rounded rects, thick
  lines, arcs, alpha blending) draws the scene procedurally, pixel by pixel;
- a hand-rolled PNG writer (`zlib` + `struct` from the stdlib) encodes the
  1024×1024 RGB canvas to `/output/entry.png`.

The program is fully deterministic: run it twice and the output PNG is
byte-identical both times (verified: same sha256, 1024×1024, ~23 KiB,
well under the 1 MiB cap).

## Run it

```sh
python3 main.py
# writes /output/entry.png (override with ENTRY_OUTPUT=/path/entry.png)
```

Requires Python 3.11+ and nothing else.

## Verification

Two consecutive runs were compared before submitting:

- output: `/output/entry.png`, 1024×1024 px, ~23 KiB (cap: 1 MiB)
- both runs produced byte-identical files (same sha256)
- the picture was checked visually: kitten, teacup, butterfly and paws all
  read clearly at a glance

## License

MIT — see [LICENSE](LICENSE).
