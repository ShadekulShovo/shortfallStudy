# Addendum, written 2026.12.05 01:31 UTC, after seeing results
The first note is left unedited. These choices came later and are post hoc.

1. Rice calendar: the first note said it would run only if window features existed. Only about 69 percent of weighted area had them,
   so the weather features were recomputed from the raw MERRA 2 blocks with the notebook cell 5.1 engine
   (matched stored windows, worst relative gap 6e-8). 18 training rows from 1981 (2 countries) keep main calendar weather.
2. Component B: the rule of keeping only GAEZ values above 0, with percentiles ranked after merging, was found by trying
   48 readings until the logged validation value was matched. The same rule was then applied to test years.
3. H2 is read by the paired difference and its 95 percent interval. The saved verdict is not replaced by any rebuilt or sensitivity run.
