# Speech Worker proof of concept (PA2)

Tests the riskiest part of VocaSales: local transcription of Russian, Kazakh and mixed speech, and anchoring
of detected objections to timestamps. Report: [`docs/pa2/F_poc_report.md`](../../../docs/pa2/F_poc_report.md).

## Requirements

- Python 3.10 or newer, about 1 GB of free disk space for the `small` model.
- macOS for the synthetic clips (they use the built-in voices Milena and Aru). On other systems, use your
  own consented recordings (see below).

We pin PyAV to 16.1.0 because 19.1.0 rejected the `metadata_errors` argument that
`faster-whisper` passes to `av.open()` when reading the PT-05 audio clip.

## Run

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r src/worker/requirements-poc.txt
sh src/worker/poc/make_synthetic_clips.sh
python src/worker/poc/run_asr_poc.py --manifest src/worker/poc/manifest_synthetic.csv
python src/worker/poc/run_asr_poc.py --manifest src/worker/poc/manifest_synthetic.csv --force-language
python -m pytest tests/python -q
```

The first run downloads the Whisper `small` model (about 460 MB) from Hugging Face into the local cache.
Results are written next to the manifest as `*_results.md` and `*_results.json`.
Use `--model medium` or `--model large-v3-turbo` to compare models.

## Team recordings

1. Copy `manifest_team_template.csv` to `manifest_team.csv`.
2. Put the WAV files in `clips/` (audio files are ignored by Git and must not be committed).
3. Write the exact spoken words in `reference` after listening, and set `consent` to `yes` only when every
   speaker has given written consent. Rows without `consent=yes` are skipped.
4. Run `python src/worker/poc/run_asr_poc.py --manifest src/worker/poc/manifest_team.csv --force-language`.

## Files

| File | Purpose |
|---|---|
| `run_asr_poc.py` | Runs ASR, WER scoring, objection detection and evidence linking for a manifest |
| `make_synthetic_clips.sh` | Generates the nine synthetic clips |
| `manifest_synthetic.csv` | Clip list with reference text, language and planted objection category |
| `manifest_team_template.csv` | Template for consented team recordings |
| `../speech_worker/` | Components ASR Adapter, WER Scorer, Objection Detector, Evidence Linker |
