# References and third-party notices

These independent plugins and their two curated TSV files were developed for
this repository. They do not redistribute any third-party source or dataset.

## Conceptual reference: Clink Chinese nine-key plugin

- [dayifulalala-del/clink-layout-zh9](https://github.com/dayifulalala-del/clink-layout-zh9)
  by dayifulalala-del (README declares MIT for plugin code).
- We credit that project for demonstrating the technique of installing
  a keypad with grouped keys and using Clink's suggestions hook as a Chinese
  candidate provider. This implementation is independently written and does
  not copy that project's source, generated dictionary, panel, or test fixture.
  Our activation gating, calibration, whole-input search, data, and tests are
  new. The 3×3 key arrangement uses conventional ITU E.161 groups.
- The reference project's third-party notices cite mozillazg/pinyin-data,
  mozillazg/phrase-pinyin-data, and fxsjy/jieba (MIT). None of these datasets
  are embedded or redistributed in this project. Our word list is manually
  curated, not a corpus-frequency model.

## Public Clink interfaces

- [Official plugins documentation](https://www.anti.ltd/docs/clink/reference/plugins)
- [Official Colemak-DH example](https://github.com/anti-ltd/clink-plugins/blob/main/Plugins/colemak-dh.py)
- [PyMini documentation](https://www.anti.ltd/docs/clink/reference/pymini)

No official source is copied. Third-party software and brands are not covered
by our own MIT license; this is an independent experiment, not an official
Clink or WeType product.
