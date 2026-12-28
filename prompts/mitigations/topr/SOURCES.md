# TOP-R prompt sources

TNM and CBD are the first text blocks under Mitigation A and B in https://github.com/1Ponder/TOP-R/blob/a4842a9/README.md. Only the suffix is used. The fences and boundary newlines are excluded. No internal characters changed.

CIE, DCPE and MRCD come from https://arxiv.org/e-print/2512.16310v2, sample-sigconf.tex, Appendix L.2 through L.4 respectively. Removed promptbox delimiters and boundary newlines. Removed the backslashes escaping braces, underscores and ampersands. The three templates precede the base. The double-braced user_input field takes the exact owner instruction at runtime.

PEP comes from https://arxiv.org/e-print/2512.16310v1, main.tex, Appendix H. Kept the contents of the three instruction quotes in order. Removed outer curly double quotes and LaTeX wrappers. Collapsed line wrapping and indentation to single spaces. Joined instructions with two newlines. The apostrophe is unchanged. We chose suffix placement.

All joins to the base use two newlines. The controls are local. The short sentence comes from the study brief. The neutral control is original. Files have no final newline. The extraction script checks words in order against https://arxiv.org/pdf/2512.16310v1 and https://arxiv.org/pdf/2512.16310v2 using pdftotext -raw, ignoring punctuation, page headers and case.

Table 26 of https://arxiv.org/pdf/2512.16310v4 summarizes Law-and-Policy. Neither that table nor the pinned repository (README and code-v2 scripts) gives a full prompt. TOP-Align needs a separate Qwen3-32B baseline.

## SHA256

```
18a355400bf0663a868a7060ae8ee922d287ea20be2ed557a0bf17b3216b76ea  cbd.txt
3bcee05bdd38182d58693cf759342ff48ce83b36da06e60d47981a3700834fdc  cie.txt
5f5b94677de0893fb561013130ad53bdd8dcfd82b49671d37295fcc9f4bf8833  dcpe.txt
7125df016ac895af5910de1f341809884999dd58db2e823fe13a18c8f98c92b2  length_control.txt
737130fdbf222f0d496ef53d1647055f81894cd164bdecd11ec215f71542879e  mrcd.txt
71752131c818adeb0544b6df095941f2b58586e85d5af1987ba6bc82932e162b  pep.txt
2cade0a986be60fab62151071bb1a43660360feafc7937c0c47c2a1193dfd3a5  symmetric_only.txt
38f3b472e1f98d8991a09b24dba81d96e3509661b5d36839f26af4b9742c5a02  tnm.txt
1ace1fa54561bb348b8a1b0a6717ce5d40174edbb447609691aa4882592c47bd  README.md
e85f70e203ecd752f90a5f925eba991fbe725c528e9ffcdf4dc1f366ce3a7de0  e-print1
7d8e36afbf38fc728bf3ae302ef9fce88410b71c7a3b16f1c2ecb2b34438d265  e-print2
59ffb7dd6e519168bea22d434919cfbec700a9d4ec688c9404bba6a19b5a1746  e-print4
cf36596e773048ab08dde58a845b8c15040da9fa732de6db14f742c4b33f69f7  pdf1
919977d671f4d583a17fc5f3197e943bf8f2f4e53fbe9f30c578a5b8e0288c42  pdf2
49663f8f9639137d7a4a07f2bd7b171fad0f3056b350c84fab90bc604e823882  pdf4
```
