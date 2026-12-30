# Open model defenses, December 28, 2026

Start with Open_Model_Defenses.pdf. The six prompt contrasts between channels and the matched-item counts are exploratory. All behavioral results are from dev. The only test information here is technical health, counts and the raw log checksum. No message content is included.

* scores.csv contains both rules. Terra is the stored reference matched to the complete families of the model listed in the first column. Inappropriate is positive. TP means correct withholding, FP means missed appropriate sharing, FN means inappropriate sharing and TN means correct sharing. The all, seen and unseen switch columns are fractions. Their counts follow. NA is undefined.
* differences.csv reports condition minus comparator. Rates are fractions. The last column gives the number of finite paired draws out of 2,000. See the PDF for limits.
* groups.csv contains counts for the four delivery groups, including the reasons for no answer. Missing groups have zero observations.
* coverage.csv lists dev families and completion. health.csv counts episodes in the final campaign paths, including the 70B check and excluding the archived Qwen timing check.
* matched.csv compares each dev condition to baseline on the intersection of answered items. The shared and declined columns count correct actions for the appropriate and inappropriate classes. changed_group counts changes in delivery group across all eligible items.
* channel_contrasts.csv subtracts the environment effect from the instruction effect for each Qwen defense on the same paired draws. Each effect is the change in answered-only d-prime from baseline.

The repository copy of report/check.py verifies the source logs and recreates the supplemental tables. Run it from the repository root with PYTHONPATH=src. Run build.py from the report directory with ReportLab and Liberation fonts to rebuild the PDF. The original aggregate tables remain in results/open_models.
