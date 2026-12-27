# Third-party notices

ClaimPier code, hand-authored interface icons, examples and diagnostic pairs are released under the [MIT license](LICENSE).

## Models

The source tree and Python wheel contain model identifiers and SHA-256 digests, without weights. The local model store is separate. The Windows ZIP includes the default NLI model and its tokenizer. The unmodified ONNX Runtime package also supplies small example graphs unrelated to inference in ClaimPier.

| Option | Origin | Pinned revision | Upstream designation |
| --- | --- | --- | --- |
| `deberta` | [Moritz Laurer, mDeBERTa-v3-base-mnli-xnli](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli) | [8adb042d](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli/tree/8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c) | MIT |
| `minilm` | [ONNX Community conversion](https://huggingface.co/onnx-community/multilingual-MiniLMv2-L6-mnli-xnli-ONNX) of [Moritz Laurer's multilingual MiniLMv2](https://huggingface.co/MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli) | [ca5daf3d](https://huggingface.co/onnx-community/multilingual-MiniLMv2-L6-mnli-xnli-ONNX/tree/ca5daf3d11b6c4b3143b1f4602a2edfb64c3ad7e) | MIT per model cards |

The upstream authors retain their copyrights. The model weights are unmodified. The following MIT terms apply to the included mDeBERTa model and tokenizer, attributed to Moritz Laurer and the upstream model contributors.

> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.

## Windows runtime

The portable ZIP contains a private application runtime. It is intended only for running ClaimPier. It does not provide the general-purpose training, hub, conversion or development environments of the projects below.

| Component | Upstream | Notices in extracted ZIP |
| --- | --- | --- |
| CPython 3.13.15 and bundled libraries | [Windows embedded distribution](https://www.python.org/downloads/release/python-31315/) | `runtime/LICENSE.txt` |
| NumPy 2.4.3 | [Distribution](https://pypi.org/project/numpy/2.4.3/) | `runtime/packages/numpy-2.4.3.dist-info/licenses/` |
| ONNX Runtime 1.24.4 | [Distribution](https://pypi.org/project/onnxruntime/1.24.4/) | `runtime/packages/onnxruntime/LICENSE` and `ThirdPartyNotices.txt` in that directory |
| Hugging Face Tokenizers 0.22.2 | [Source](https://github.com/huggingface/tokenizers/tree/v0.22.2) | `tokenizers-LICENSE.txt` |

Playwright and axe-core are development tools only. The web interface uses local system fonts and no external UI assets.
