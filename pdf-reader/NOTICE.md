# Shared Zep Tepi PDF reader — sources, licences and limitations

This is a static PDF-reading and on-device translation integration for the Zep Tepi website. It provides no translation backend, paid API or account requirement. The reader itself contains no advertising or analytics scripts. The website's existing advertising and GoatCounter scripts are outside the reader and have been preserved, not added by this update.

## Main-homepage Standard / Translate switch

The current main-index integration opens each PDF directly in the browser's original viewer first. Its upper toolbar button switches **Translate ↔ Standard**. Translate replaces that same content iframe with this translation reader and opens its translation panel immediately; it does not start model inference or bypass download consent. Standard navigates the iframe back to the original PDF URL, unloading this reader. There is no hidden parallel PDF parser/viewer. Browser-native PDF features depend on the visitor's browser and installed viewer.

Switching does not synchronize or preserve native-viewer page position, zoom, sidebar state or unsaved annotations. Save any edits before switching. This package updates the main homepage, not the individual paper-detail HTML pages.

## Libraries

- **PDF.js / pdfjs-dist 4.10.38**, Mozilla, Apache-2.0. Browser modules, PDF worker, CMaps and standard fonts are fetched from the version-pinned jsDelivr npm distribution when a PDF reader opens. Source/licence: https://github.com/mozilla/pdf.js/blob/v4.10.38/LICENSE .
- **Transformers.js 3.8.1**, Hugging Face, Apache-2.0. The bundled browser build `transformers.min.js` loads after consent to a downloadable model. Source/licence: https://github.com/huggingface/transformers.js/blob/3.8.1/LICENSE .
- **ONNX Runtime Web**, Microsoft, MIT. Runtime/WASM assets are selected by the pinned Transformers.js distribution. Single-thread WASM avoids requiring special cross-origin-isolation hosting headers. Licence: https://github.com/microsoft/onnxruntime/blob/main/LICENSE .
- **OpenCC-js 1.0.5**, MIT. A local JavaScript converter normalizes Chinese output to Simplified characters or Hong Kong-style Traditional characters. It loads from the pinned jsDelivr distribution only when a downloadable Chinese engine is initialized. This is script/variant conversion, not a separate translation service or spoken-Cantonese translation. Source/licence: https://github.com/nk2028/opencc-js ; https://cdn.jsdelivr.net/npm/opencc-js@1.0.5/LICENSE .

These dependencies and model weights are referenced from public hosting, not bundled into the website archive. No executable model-repository code is enabled.

## Models and target controls

Models originate with Helsinki-NLP / OPUS-MT and OPUS parallel corpora. The table records upstream licences; the pinned ONNX conversions are by Xenova except Hebrew, which is converted by sivelsguy.

| Reader choice | ONNX repository | Pinned revision | Upstream licence |
|---|---|---|---|
| Spanish | Xenova/opus-mt-en-es | `4b002a4c7edd54a7ced58877258b87f7efd3f892` | Apache-2.0 |
| French | Xenova/opus-mt-en-fr | `28726206f80896b90035bd99cccd5cc1e151f916` | Apache-2.0 |
| German | Xenova/opus-mt-en-de | `1ca130c44c4c5441ef16d48aae521a424ab644f7` | CC BY 4.0 |
| Italian | Xenova/opus-mt-en-it | `075406e3c8c2c30634d4a1bd8f00c21d9e162011` | Apache-2.0 |
| Arabic | Xenova/opus-mt-en-ar | `034a684356c19021a187cda4d7f823298b913921` | Apache-2.0 |
| Hebrew | sivelsguy/opus-mt-en-he-onnx | `fc3befc3af12cd004ae65e9c36ea77858c19157c` | Apache-2.0 |
| Brazilian Portuguese | Xenova/opus-mt-en-ROMANCE | `9d2ba69ac80c8e8453c3d9a1e2323a0e7b8ca3cd` | Apache-2.0 |
| Polish | Xenova/opus-mt-en-mul | `e57f9759f8e1e9ed97067bfc11e53e1eab63e57e` | Apache-2.0 |
| Hindi | Xenova/opus-mt-en-hi | `7aad72006a1588a9c3485ed6203aed99eebbc872` | Apache-2.0 |
| Simplified / Traditional Chinese | Xenova/opus-mt-en-zh | `046f55aec303cdee3e0318604406d4df20f1e8ea` | Apache-2.0 |

Model repositories are at `https://huggingface.co/<repository>`. Upstream cards are at `https://huggingface.co/Helsinki-NLP/opus-mt-en-<suffix>`, using `he`, `ROMANCE`, `mul`, `hi` and `zh` for the corresponding additions.

**Brazilian Portuguese is an actual model target, not just a menu label.** The reader prefixes inference input with the model's trained `>>pt_br<<` token. Its vocabulary also contains the distinct `>>pt_PT<<` target, which this choice does not use. Real tests produced Brazilian forms including “ônibus”, “trem”, “suco” and “sorvete”; regional consistency is not guaranteed for every term.

Polish similarly selects `>>pol<<` in the multilingual model. Chinese scripts share one set of model weights and apply local OpenCC conversion. The Traditional choice is standard written Chinese in Traditional characters with Hong Kong variants; it must not be described as Cantonese translation. Hindi is one option for readers in multilingual India, not an assumption about every reader's language.

Approximate combined quantized encoder/decoder weights, excluding tokenizer/config/runtime:

- Hebrew: **147,166,376 bytes** (UI: about 148 MB).
- Brazilian Portuguese: **113,112,546 bytes** (about 114 MB).
- Polish: **112,196,598 bytes** (about 113 MB).
- Hindi: **109,976,118 bytes** (about 110 MB).
- Chinese: **113,112,546 bytes** (about 114 MB, shared by the two script choices).
- Earlier Spanish/French/German/Italian/Arabic models: approximately 105–130 MB each.

Project and licence links: https://github.com/Helsinki-NLP/OPUS-MT-train ; https://opus.nlpl.eu/ ; https://www.apache.org/licenses/LICENSE-2.0 ; https://creativecommons.org/licenses/by/4.0/ .

## Engine selection, privacy and storage

Hebrew, Brazilian Portuguese and both Chinese script choices use their downloadable engine directly. Other languages try a browser-provided local Translator API in Automatic mode, then offer the downloadable engine when unavailable. Browser-managed language packs can also require downloads. Native API support varies by device/browser; documentation: https://developer.chrome.com/docs/ai/translator-api .

No translation model is fetched merely by opening a page/PDF or revealing the translation panel. A consent action is required. Only the selected model initializes; one active worker is retained at a time. Files may be reused from browser caches, but storage can be unavailable or evicted. A new reading session may ask permission again even when files are cached. Downloadable engines can be slow or exceed memory on older devices.

Paper text is processed on the reader's device, not submitted to a translation service. Static asset hosts (jsDelivr, Hugging Face and its model-file CDN) receive ordinary download-request metadata. Native engines may contact their browser vendor for language-pack downloads. The selected language is stored locally, where available, so it carries between papers; this preference stores no paper text. Completed translated-page content is held in the current reader's memory, not persisted by this application.

Only same-origin PDFs are accepted by this reader. It does not proxy external/paywalled reference PDFs or bypass their access restrictions. Original PDF links and downloads remain available when translation fails.

## Accuracy and preservation

**Machine translation is not a verified scientific edition.** Outputs can mistranslate specialist terms, alter proper names, omit wording or misinterpret numbers, references and abbreviations. Actual Hebrew tests confused BP (before present) with blood pressure and stone vessels with blood vessels. Real Polish sample output also contained grammatical/diacritic errors. Browser execution or script checks do not establish semantic accuracy.

Original English is shown by default for comparison. The original PDFs are neither modified nor replaced. Tables, equations and figures remain available in those originals. The extractor does not reconstruct complex table layouts and includes no OCR; an image-only page can render while offering no selectable text to translate.

The Hebrew path retains its short sentence/clause segments, bounded generation and repetition controls. Typographic quotes/dashes and compatibility forms are normalized only for its inference input. DOI/copyright/licence lines are retained as source text in that path, and the generic Abstract heading has a fixed Hebrew UI label. Other paper prose is translated on demand, not maintained as pretranslated editions.
