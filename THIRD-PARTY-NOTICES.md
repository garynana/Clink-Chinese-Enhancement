> V0.6 compatibility release restores the original V0.3 lexicon. The AOSP-derived subset described here remains in the repository for reproducibility of historical V0.5 only; the current native plugin does not include it.

# References and third-party notices

## AOSP PinyinIME (new native candidate plugin data)

Starting with native candidate plugin v0.5.0, `aosp_subset.tsv` and the packed
word/reading/frequency index derived from it are adapted from the Android Open
Source Project PinyinIME raw dictionary.

Copyright (c) 2009 The Android Open Source Project. Licensed under the Apache
License, Version 2.0. Modifications: filtered common words, joined syllables,
weighted ranks and packed index. See [AOSP source and reproducibility](AOSP-SOURCE.md)
and the [full upstream Apache NOTICE and license](licenses/AOSP-PinyinIME-NOTICE.txt).
The complete notice is embedded in the native plugin source as well. This
dataset is separate from the independently authored MIT code and original
curated `lexicon.tsv`. The standalone Z9LAB plugin is unchanged and does not
contain any AOSP data.

## Conceptual reference: Clink Chinese nine-key plugin

- [dayifulalala-del/clink-layout-zh9](https://github.com/dayifulalala-del/clink-layout-zh9)
  by dayifulalala-del (README declares MIT for plugin code).
- We credit that project for demonstrating the technique of installing
  a keypad with grouped keys and using Clink's suggestions hook as a Chinese
  candidate provider. Z9LAB is independently written and does not copy that
  project's source, generated dictionary, panel, or tests. The activation
  gating, calibration, whole-input search, data, and tests are original.
  The 3×3 key arrangement uses conventional ITU E.161 groups.
- The reference project's notices cite mozillazg/pinyin-data,
  mozillazg/phrase-pinyin-data, and fxsjy/jieba. None of these datasets
  are embedded or redistributed here.

## Public Clink interfaces

- [Official plugins documentation](https://www.anti.ltd/docs/clink/reference/plugins)
- [Official Colemak-DH example](https://github.com/anti-ltd/clink-plugins/blob/main/Plugins/colemak-dh.py)
- [PyMini documentation](https://www.anti.ltd/docs/clink/reference/pymini)

No official application source is copied. Third-party software and brands
are not covered by our independently authored MIT license. This is an
independent experiment, not an official Clink or WeType product.
