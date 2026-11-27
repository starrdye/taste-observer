# References

Every key below is used in the code or docs, and every author, year, journal and DOI was read from Crossref on
2026-11-25 (not typed from memory). A test fails if a key used in `taste_observer/` is missing here.
"Read as": what the project actually read (abstract, excerpt, full text), so you can see how far each claim rests.

## Models this project builds on or compares with
- **isetbio_jov** Cottaris NP, Jiang H, Ding X, Wandell BA, Brainard DH (2019). A computational-observer model of spatial
  contrast sensitivity: Effects of wave-front-based optics, cone-mosaic structure, and inference engine. *Journal of Vision*
  19(4):8. doi:10.1167/19.4.8. Read as: abstract and excerpts. The design precedent (stimulus, then receptor mosaic, then
  observer, with per-person mosaic parameters).
- **isetbio_chapter** Wandell BA, Brainard DH (2023). Principles and consequences of the initial visual encoding. In *New Handbook
  of Mathematical Psychology*, 1-41. doi:10.1017/9781108902724.002. Read as: an author's PDF of the ISETBio chapter, excerpts.
  Source of the statement that L:M cone ratios differ substantially between people.
- **wu_zhao_2020** Wu Z, Zhao K (2020). Taste of time: A porous-medium model for human tongue surface with implications for
  early taste perception. *PLOS Computational Biology* 16(6):e1007888. doi:10.1371/journal.pcbi.1007888. Read as: abstract and
  excerpts. Transport assumptions in `transport.py` follow its sip-and-hold set-up; the code is NOT a reproduction of it.
- **pulsation_2021** Wu Z, Zhao K (2021). Impact of pulsation rate and viscosity on taste perception: Application of a porous
  medium model for human tongue surface. *Computers in Biology and Medicine* 134:104419. doi:10.1016/j.compbiomed.2021.104419.
  Read as: abstract and excerpts (reports R2 above 0.97 against published sweetness data).
- **lazovsky_2025** Lazovsky VA, Stasenko SV, Khismatullin RK, Kazantsev VB (2025). Computational advances in taste perception: From
  ion channels and taste receptors to neural coding. *Brain Sciences* 16(1):10. doi:10.3390/brainsci16010010. Read as: abstract
  and large excerpts. Its preprint states "Code ... is available from the corresponding author on reasonable request", so no
  public code was found.

## Numbers used
- **fstr2023** Toko K (2023). Recent development of taste sensors. *Food Science and Technology Research* 29(2):87-99.
  doi:10.3136/fstr.fstr-d-22-00195. Read as: excerpts. Human detection thresholds (bitter several uM, sour about 0.1 mM, salty 1 to
  10 mM, sweet 3 to 30 mM, umami about 1 mM) as quoted there from earlier studies.
- **sensory_scales_taste** Stevens SS (1969). Sensory scales of taste intensity. *Perception & Psychophysics* 6(5):302-308.
  doi:10.3758/bf03210101. Read as: excerpts. Exponents: sucrose 1.3, sodium chloride 1.4, quinine sulfate 1.0.
- **intensity_scales_mix** Moskowitz HR (1971). Intensity scales for pure tastes and for taste mixtures. *Perception & Psychophysics*
  9(1):51-56. doi:10.3758/bf03213027. Read as: abstract and table excerpts. Exponents 1.0 to 1.1 (sour, bitter), 1.3 to 1.5
  (sweet, salt); a second taste present did not change the exponent.
- **sugar_sweetness** Moskowitz HR (1970). Ratio scales of sugar sweetness. *Perception & Psychophysics* 7(5):315-320.
  doi:10.3758/bf03210175. Read as: abstract. Sugar exponent about 1.3; variability proportional to concentration.
- **fp_pores_1990** Miller IJ, Reedy FE (1990). Quantification of fungiform papillae and taste pores in living human subjects.
  *Chemical Senses* 15(3):281-294. doi:10.1093/chemse/15.3.281. Read as: abstract. Papillae 22.1 to 73.6 per cm2 (mean 41.1 +- 16.8);
  taste pores 36 to 511 per cm2 (mean 193 +- 133, n=10); 3.75 +- 1.4 pores per papilla.
- **mixture_2010** Green BG, Lim J, Osterhoff F, Blacher K, Nachtigal D (2010). Taste mixture interactions: Suppression, additivity, and
  the predominance of sweetness. *Physiology & Behavior* 101(5):731-737. doi:10.1016/j.physbeh.2010.08.013. Read as: abstract and
  results excerpts. Maximum suppression in the quaternary mixture: sweet 42.7%, salty 84.5%, sour 83.2%, bitter 86.2%.

## Context for individual differences (used in docs, not in code)
- **bufe_2005** Bufe B, Breslin PAS, Kuhn C, et al. (2005). The molecular basis of individual differences in phenylthiocarbamide and
  propylthiouracil bitterness perception. *Current Biology* 15(4):322-327. doi:10.1016/j.cub.2005.01.047. Read as: abstract.
- **robino_2022** Robino A, Concas MP, Spinelli S, et al. (2022). Combined influence of TAS2R38 genotype and PROP phenotype on the
  intensity of basic tastes, astringency and pungency in the Italian taste project. *Food Quality and Preference* 95:104361.
  doi:10.1016/j.foodqual.2021.104361. Read as: abstract.
- **webb_2015** Webb J, Bolhuis DP, Cicerale S, Hayes JE, Keast R (2015). The relationships between common measurements of taste
  function. *Chemosensory Perception* 8(1):11-18. doi:10.1007/s12078-015-9183-x. Read as: abstract.
- **hayes_keast_2011** Hayes JE, Keast RSJ (2011). Two decades of supertasting: Where do we stand? *Physiology & Behavior* 104(5):1072-1074.
  doi:10.1016/j.physbeh.2011.08.003. Read as: abstract and excerpts.
- **bartoshuk_2000** Bartoshuk LM (2000). Comparing sensory experiences across individuals: Recent psychophysical advances illuminate
  genetic variation in taste perception. *Chemical Senses* 25(4):447-460. doi:10.1093/chemse/25.4.447. Read as: excerpts.
- **roper_chaudhari_2017** Roper SD, Chaudhari N (2017). Taste buds: cells, signals and synapses. *Nature Reviews Neuroscience*
  18(8):485-497. doi:10.1038/nrn.2017.68. Read as: excerpts.
