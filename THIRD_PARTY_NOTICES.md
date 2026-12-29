# Third-Party Notices

This repository is licensed under the [MIT + No Capture License (MITNC-1.1)](LICENSE) (a source-available license, not OSI open source), except where noted below.

## Adapted Open-Source Code

### Astro-Han/karpathy-llm-wiki

- **Source**: <https://github.com/Astro-Han/karpathy-llm-wiki>
- **License**: MIT License
- **Usage in this repository**: `scripts/check_evidence.py` adapts the candidate-extraction regular expressions and three-sweep mechanical evidence-checking design from `scripts/check_evidence.py` in `Astro-Han/karpathy-llm-wiki`, extended here for YAML `sources:` frontmatter, Chinese quotation marks, and PDF manual-review routing; shared Markdown code-fence handling (`fence_opener`, `is_fence_closer`, `strip_fences`) is implemented in `scripts/wiki_common.py`.

```text
MIT License

Copyright (c) 2026 Yuhan Lei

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
```

Upstream-derived portions remain governed by the original MIT License above; original additions and modifications by this repository's maintainer are licensed under MITNC-1.1 to the extent of the maintainer's rights.

## Bundled Third-Party Agent Skills

### obsidianmd/obsidian-skills

- **Source**: <https://github.com/obsidianmd/obsidian-skills> (commit `43d0e1f`)
- **License**: MIT License
- **Usage in this repository**: Official Obsidian skills vendored verbatim under `.agents/skills/` (`defuddle`, `json-canvas`, `knap`, `obsidian-bases`, `obsidian-cli`, `obsidian-headless`, `obsidian-markdown`). These files remain governed by the original MIT License below and are excluded from this repository's MITNC-1.1 license.

```text
MIT License

Copyright (c) 2026 Steph Ango (@kepano)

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
```

## Conceptual References

The following public projects inspired high-level workflow and architectural ideas documented in `user-guide.md` and `user-guide.en.md`. No source files or template text from these projects are included in the current framework distribution:

- Andrej Karpathy, *LLM Wiki* gist (<https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f>)
- `josephmqiu/karpathy-llm-wiki-template` (<https://github.com/josephmqiu/karpathy-llm-wiki-template>)
- `shannhk/llm-wikid` (<https://github.com/shannhk/llm-wikid>)

## AI-Assisted Visual Assets

- The voxel illustration subject in `.github/assets/source/hero-subject.png` was generated with an AI image generation tool and composited with project-authored SVG layouts (`.github/assets/source/hero-layout.svg`, `.github/assets/source/hero-layout-en.svg`) to produce `.github/assets/hero.png` and `.github/assets/hero-en.png` (see `.github/assets/source/hero-prompt.txt`).
- This repository's [MITNC-1.1 license](LICENSE) applies to these visual assets only to the extent of rights held by the maintainer under applicable law and underlying service terms.

## Third-Party Trademarks and Ecosystem Tools

- Third-party product names, service names, and remotely rendered badge graphics (such as Shields.io badges) referenced in documentation remain the property of their respective owners, are **excluded from this repository's MITNC-1.1 license**, and are mentioned solely for identification and compatibility context without implying official affiliation or endorsement.
- Optional third-party applications, plugins, and packages referenced in the documentation (such as Obsidian, Obsidian Web Clipper, Galaxy View, Material Icon Theme, and `@tobilu/qmd` installed locally on demand into `.qmd/`) are not bundled in this repository and remain subject to their respective licenses and terms.
