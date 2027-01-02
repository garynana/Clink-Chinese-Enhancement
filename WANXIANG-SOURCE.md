# Rime Wanxiang data provenance (v0.10 native candidate plugin only)

Attribution: **amzxyz / Rime Wanxiang (万象拼音数据与工具中心)**. The additional 608 short word/readings in `wanxiang_subset.tsv` are adapted from the following upstream data, licensed CC BY 4.0.

- Source: [jichu.dict.yaml at the pinned commit](https://github.com/amzxyz/rime-wanxiang-data/blob/eec6c4d597d86b2eddf7df744e94e83a42921a6d/dicts/jichu.dict.yaml)
- Commit: `eec6c4d597d86b2eddf7df744e94e83a42921a6d`; file blob: `a8a9dc2ab35b0d6a58fe912142c0493ab155055e`.
- [License scope](https://github.com/amzxyz/rime-wanxiang-data/blob/eec6c4d597d86b2eddf7df744e94e83a42921a6d/LICENSE-SCOPE.md) explicitly includes the original dictionaries and pinyin data; [third-party component notices](https://github.com/amzxyz/rime-wanxiang-data/blob/eec6c4d597d86b2eddf7df744e94e83a42921a6d/NOTICE.md). No source code, third-party components, models, or raw underlying corpus are redistributed.
- [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [copy of upstream licence](licenses/WANXIANG-CC-BY-4.0.txt).
- SHA-256 of the upstream dictionary file: `f6545706f2a108b40bafaaa26153985667794643d2654a00f68147c4c8177dcb`; 51,871,804 bytes.
- Adapted subset SHA-256: `b88c8ec40f19cdd19ccd94a3d5d5fa5d0ca7f761bafd3ea0c6030e70bf6cd70a`. Attribution/source/licence links and changes are also embedded in the standalone generated plugin source.

## Changes and selection

Keep 2–4 CJK characters and one explicitly annotated Pinyin syllable per character; strip tones, map ü to v, join syllables, select high-weight common short readings and round-robin everyday life domains, and preserve original v0.8 candidates and rankings. All added terms have a visible slot within their code's first two **plugin** candidates. The upstream weights are logarithmically normalized historical corpus-derived weights, not user typing frequency or direct measurements of WeType/Clink; do not compare them numerically with the separate AOSP scores. Published artifact is an independently authored exact phonetic candidate plugin, not the Wanxiang input method or language model.

Normal offline build reads the checked-in selected subset, AOSP subset and original lexicon. No download in CI or runtime.

To reproduce the subset independently, fetch the pinned source dictionary as `wanxiang-jichu.dict.yaml`, verify the SHA-256 above, and run:

```bash
python build.py --select-modern
python tools/build-manifest.py --repository garynana/Clink-Chinese-Enhancement
python tools/evaluate-modern.py
```

The 140-word independent synthetic holdout in `benchmarks/modern_blind_holdout.tsv` was authored separately without consulting the corpus or selection, and is not used by the selector. It measures top-two *plugin* exact T9 candidate coverage (53 → 79) and first *plugin* exact Pinyin coverage (52 → 78), not a live input-method accuracy metric. Native UI behavior is outside this offline analysis.
