# What the experiment measures

**Question.** Can a reference set of known image patterns flag a withheld group and retrieve visually related cases? This implementation is a reproducible engineering baseline. It has no trained medical knowledge.

## Image representation
slice-grid-1 clips each slice at its first and 99.8th percentiles, maps to 8-bit grayscale and area-resizes to a 12 × 12 grid. Flattened features lie in [0,1]. A constant or invalid slice is rejected. A subject vector averages all their cached slice vectors. This weights studies with more slices more heavily. Relative display window and level affect only the preview. The viewer starts at width 1 and level 0.5 in the clipped scale.

## Exploration
Distance is the root mean square of corresponding feature differences. PhenoTwin ranks the selected slice against other subject averages by one minus distance. A preview uses the first ordered slice of the target. ZeroLabel scores a subject against its closest other subject. Flag if above the whole sample's 95th percentile nearest-neighbour distance. This relative cutoff can flag normal variation and miss a dense unusual group. It is exploratory and lacks calibration or uncertainty bounds.

The map projects subject means onto two principal components. DBSCAN operates on full distances with minimum samples three and radius equal to the cutoff floored at 0.000001. Group −1 is noise. The stability measure compares assignments after increasing radius by 15% via adjusted Rand index (ARI). It does not test stability across sites or random samples.

## Blind evaluation
The split routine uses category codes solely to allocate subjects. A seeded generator (37) shuffles each category. Floor of 0.67 times each known group enters training. All withheld subjects and other known subjects enter the shuffled test set. No exploratory PCA, threshold or group membership is reused. Fit PCA and the nearest-neighbour cutoff on known training vectors only. Test score is distance to the closest training vector. Cluster test vectors together using the locked training radius. This clustering step is transductive. Test categories are revealed for evaluation. IDs, configuration, cutoff, assignments and results appear in the JSON export. Keep the exact input dataset and software versions for replay.

- AUROC and trapezoidal area under the precision-recall curve (AUPRC) use continuous scores. Average precision uses a stepwise convention. The positive class is withheld.
- Precision, recall, F1 and false-positive rate use the fixed threshold. Undefined precision or F1 from no predicted positives is reported as zero.
- Baseline AUROC uses absolute deviation from training mean grayscale intensity. ARI includes noise as one group. Purity counts the majority category per non-noise cluster divided by total clustered subjects. Undefined purity is unavailable. Coverage is the non-noise fraction.
- Precision at three measures same-category retrieval among other test subjects after unblinding. It does not measure retrieval from a labelled clinical reference collection.
- Scanner strata show test size, withheld and flagged counts per pseudonymous manufacturer/model combination. Different scanners may share a code. Unknown equipment, anatomy, orientation, protocol, age and selection effects remain uncontrolled.

The synthetic generator makes grayscale ellipses with texture, offsets and noise. B and C add bright disks at different locations. High separation on these patterns provides no evidence of clinical performance. Evaluation on real disease categories, independent subject identity checks, external validation, blinded expert review and confounder-controlled comparisons remain outstanding.
