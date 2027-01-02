# AOSP PinyinIME data provenance (native candidate plugin only)

The `aosp_subset.tsv` file is a modified subset of the Android Open Source
Project PinyinIME dictionary. The upstream raw dictionary is
`jni/data/rawdict_utf16_65105_freq.txt` at commit
`d33f2e4bf1660146f1d9610f48975d66f638126c`, blob
`28805ba68eb8df265c1d227fb99e841ff3302aef`.

- [Pinned raw dictionary](https://android.googlesource.com/platform/packages/inputmethods/PinyinIME/+/d33f2e4bf1660146f1d9610f48975d66f638126c/jni/data/rawdict_utf16_65105_freq.txt)
- [AOSP NOTICE / Apache 2.0](https://android.googlesource.com/platform/packages/inputmethods/PinyinIME/+/refs/heads/master/NOTICE)
- [Qt attribution explicitly identifying this raw dictionary](https://doc.qt.io/QtForMCUs/quickultralite-attribution-pinyin.html)
- [AOSP original reader, format and GBK flag](https://android.googlesource.com/platform/packages/inputmethods/PinyinIME/+/7898d76cc005bbe1c5893a9f57439561e0771cc8%5E%21/)
- [Full retained license and notice](licenses/AOSP-PinyinIME-NOTICE.txt)

Raw file SHA-256: `408700f28a56091fa07f3b849a0f134fbfc71e6b2ae9b3f52973a5b076f599ff`, 3,570,346 bytes. Copyright (c) 2009 The Android Open Source Project.
Original data and derived subset are Apache-2.0; the repository's independently
authored Python code and original `lexicon.tsv` remain under their MIT license.
The full upstream notice and license are also embedded in the generated native
plugin's source comments (whitespace only normalized). No proprietary keyboard
dictionary, uploaded user text, or other dataset is included.

## Selection and rank

The raw format contains Chinese word, upstream frequency, GBK marker, and
per-character Pinyin readings. We keep marker 0, 2–4 CJK characters, finite
positive frequencies, and one valid ASCII reading per Chinese character;
remove a small generic forum-boilerplate denylist; join syllables without spaces;
deduplicate identical word+reading using the highest upstream frequency.
All 649 original curated entries are retained. In v0.8, 387 matching AOSP
word/readings provide frequency weights and 1,000 additional high-frequency
readings supply new coverage (998 additional distinct words). Added data consists of generic words, not a user
profile. The final table has 1,647 words, 1,649 word/readings and 1,537 distinct T9 codes.

AOSP values are historical corpus frequency weights, not current measured WeType
or user typing statistics. Curated readings with no exact AOSP match receive
an explicit heuristic score `max(5000,14000-index*12)`, not an observed frequency.
For v0.8 static rank follows descending maximum score per word and original curated words take precedence within matching code buckets. V0.10 retains that entire v0.8 subset and exact candidate order, with rank encoded in each code bucket rather than IDs; see [Wanxiang additions](WANXIANG-SOURCE.md). Learned
selection counts and optional fixed context hints can only reorder candidates
already matching that exact phonetic code. The old learned-ID table is discarded
when lexicon revision changes, to avoid mapping an old numeric ID to a new word.

## Reproduce

Normal build (including GitHub CI) uses the checked-in derived subset and
original curated TSV. It performs no downloads and has no runtime dependencies:

```bash
python build.py
python test_plugin.py
```

To independently regenerate the subset, download the pinned raw file from AOSP
using its Gitiles `?format=TEXT` base64 representation, decode it to the original
UTF-16 filename in the project directory, and verify the SHA-256 above; that
full raw file is not distributed in this repository. Then run:

```bash
python build.py --select-from-raw
python test_plugin.py
```

The build verifies the upstream hash, caps new readings at 1,000, enforces the
plugin/package byte limits, and deterministically creates the compact index.
No Android engine code is used or reproduced; only a small dictionary subset
and the existing independent plugin's own logic. This is not the Google Pinyin
engine or a native Chinese language model.

Derived subset SHA-256: f390009b556b3fa1f87c41589895127d696b59a9367ae217e8d5741cda0ed76d

