# ECG heartbeat analysis

How accurately can we time heartbeats when ECG sampling drops from 360 Hz to 60 Hz?

This numerical programming project will compare three ways of estimating R-peak times on the MIT-BIH Arrhythmia Database. The baseline uses the nearest sample. The other methods fit a three-point parabola or locate a natural cubic spline's maximum with Newton's method.

The experiments will also measure heartbeat detection accuracy and evaluate k-means clustering of normal and ventricular beats.

## Project status

Initial directory structure only. Raw ECG records belong in `data/` and are excluded from Git.
