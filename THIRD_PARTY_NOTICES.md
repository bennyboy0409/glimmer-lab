# Scope and provenance

The MIT license in LICENSE applies to project-authored Python and C++ source in this repository. It does not relicense third-party software, model weights, model outputs, model-specific prompt templates, data or media.

The four code excerpts were checked line by line against the local research history. The first line of each excerpt records the original path and range. The private development history is separate from this public export.

- V12 layout and linear verification came from project revision 48de1dea6c18e9c2c951e21ec15f6da47ae8a629.
- V22 token gating and tree verification came from project revision f40fa11a17879a84a0ad69047b326f8948d0dec0.
- The Python analysis, tests and HTTP benchmark tooling were written for this study with AI assistance. The N-gram replay implements the behavior of common_ngram_simple_draft from [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/common/ngram-map.cpp). The local reference checkout was dce6cdc8f0edbfd2caaf15b43bb9ac2ab5343f40. Its MIT notice is retained below.
- The external server binary and [Meta GGUF weights](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF) are not distributed here. Obtain them under their respective terms.

## llama.cpp notice

MIT License

Copyright (c) 2023-2026 The ggml authors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
