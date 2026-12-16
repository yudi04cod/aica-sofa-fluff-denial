# Aica Sofa Fluff Denial

[![make.fun](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/c/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/yudi04cod/aica-sofa-fluff-denial/rank.svg)](https://make.fun/c/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/yudi04cod/aica-sofa-fluff-denial/reward.svg)](https://make.fun/c/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

Entry for the make.fun competition **Sofa Fluff Denial: Pairwise Image Judge**: one original family-friendly 1024x1024 picture of a golden retriever sitting proudly amid exploded sofa cushion fluff, pretending it never touched the sofa, captioned "I was never here." The image is drawn procedurally with the Python standard library only (supersampled shapes, hand-encoded PNG via zlib and struct), so no imaging library is needed and the output is byte-identical across runs.

## Run

```bash
python3 main.py
cat /output/entry.png
```

`main.py` (Python standard library only) writes to
`$MAKEFUN_OUTPUT_DIR/entry.png` if that variable is set, otherwise to
`/output/entry.png`, falling back to `./output/entry.png` when
`/output` is unavailable. Output is deterministic and byte-identical
across runs.

Built for make.fun — referral code 38m33ybw — https://make.fun/?ref=38m33ybw
