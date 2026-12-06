# Reference check for the S1 draft (2026-12-06)
Checked against publisher pages, arXiv, Crossref/OpenAlex records (via web fetch), PubMed Central, university
repositories. 35 entries; 28 confirmed (with authors, venue, year and DOI or pages where available).

## Corrected
- dartpim: arXiv v2 is now titled "Accelerating DNA Read Mapping with Digital Processing-in-Memory"; authors added
  (Ben-Hur, Leitersdorf, Ronen, Goldshmidt, Magram, Kaplun, Yavits, Kvatinsky).
- cramseq: CRAM-Seq is RNA-seq abundance quantification (IEEE TETC 10(4), 2022), not a read aligner; text changed.
- sievemem: IEEE ASAP 2023, pp. 156-164 (a DOI found in the notes belonged to RattlesnakeJake, SAMOS 2023).
- zhu2021nmr: no EDTM 2021 paper found; replaced by Zhu et al., Chinese Physics B 32(1) 018502, 2023 (N-modular
  redundancy for memristive stateful logic). Same claim.
- brackmann2023: the matching paper is Adv. Intell. Syst. 6(3) 2300579, 2024 ("Improved Arithmetic Performance by
  Combining Stateful and Non-Stateful Logic in RRAM 1T-1R Crossbars").
- li2021nvm: authors are Mukherjee, Saurav, Nair, Shekhar, Lis (DATE 2021), not "Lu et al.".
- singh2023: "Should We Even Optimize for Execution Energy? Rethinking Mapping for MAGIC Design Style", IEEE ESL 2023.
- am5: Mosquera, Garzon, Lanuzza, Teman, Yavits, IEEE JETCAS 2026 (in press), DOI 10.1109/JETCAS.2026.3689530.
- Full author lists / volumes / pages / DOIs added for magic, rapidx, filtpim, clapim, chowdhury2020, chowdhury2024,
  leitersdorf2021dac, cilasun2024, genasm (pp. 951-963), scrooge, smx, shouji, sneakysnake, hlsfilters, racer,
  bende2024 (VLSID 2024), lv2024, horowitz2014, oconnor2017, cramer.

## Still to check by hand (IEEE Xplore pages could not be read from the cloud workspace)
- tsinghua2025 (Xplore 10955400): searching for it also returns Wu et al., "A 28nm Fully Integrated End-to-End
  Genome Analysis Accelerator for Next-Generation Sequencing", IEEE TBioCAS 19(6) 1105-1119, 2025 (NYCU). Confirm
  which paper the 239 bp/uJ (0.63 uJ per read) figure comes from and whether it is JSSC.
- nycu2026 (Xplore 11562281), sotmram2023 (Xplore 10171450), irps2018 (Xplore 8353675, title from CEA archive):
  titles and authors.
- hu2019 ("Overhead Requirements for Stateful Memristor Logic", TCAS-I 2019): volume, pages, authors.
- memspice: venue ASP-DAC 2024 is from the project notes; the arXiv version shows no venue.
- brackmann2023: confirm it is the source of the 1.3-3.1e-6 Scouting-logic error rates.

## Update 2026-12-06 (after Thomas's manual check)
- tsinghua2025 removed. The 239 bp/uJ (0.63 uJ per read) figure could not be traced to a readable paper. Replaced by
  Wu et al., IEEE TBioCAS 19(6) 1105-1119, 2025 (PDF from Thomas): measured 28 nm chip, 400 MHz, 0.9 V, 2.73 W,
  16.1 mm^2, read mapping 1.7 M reads/s and 2.45 M reads/J (~0.41 uJ per read, reads up to 150 bases).
- hu2019: X. Hu, M. J. Schultis, M. Kramer, A. Bagla, A. Shetty, J. S. Friedman, TCAS-I 66(1) 263-273, 2019.
- memspice: confirmed ASP-DAC 2024, pp. 282-287, DOI 10.1109/ASP-DAC58780.2024.10473924.
- irps2018: G. Sassine et al. (CEA-Leti), "Sub-pJ consumption and short latency time in RRAM arrays for high endurance
  applications", IRPS 2018.
- Still open: nycu2026, sotmram2023, brackmann2023 (source of the error rates).
