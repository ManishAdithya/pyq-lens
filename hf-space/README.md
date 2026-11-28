---
title: PYQ Lens OCR
emoji: 🔎
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
short_description: Reads photographed exam papers for PYQ Lens
---

# PYQ Lens OCR helper

This Space only reads photos of question papers for [PYQ Lens](https://github.com/ManishAdithya/pyq-lens). The main app on Render sends photos here because a free Space has far more CPU (2 vCPUs) than Render Free (about 0.1). Photos are read and discarded straight away: nothing is stored, and there is no database.

Only signed-in PYQ Lens users can use it. Each request must carry a valid Neon Auth token.

## Settings (Space → Settings → Variables and secrets)

| Name | Value |
|---|---|
| `NEON_AUTH_BASE_URL` | same as on Render |
| `NEON_AUTH_JWKS_URL` | same as on Render |
| `CORS_ORIGINS` | `https://pyq-lens.onrender.com` |
| `PYQ_OCR_THREADS` | `2` |

Then set `OCR_SERVICE_URL` on Render to this Space's URL, for example `https://<username>-pyq-lens-ocr.hf.space`.

To pick up new code from GitHub, go to Space Settings → **Factory rebuild**.
