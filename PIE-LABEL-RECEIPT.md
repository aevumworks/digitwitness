# Pie label position is not enough: center-relative readability

Moving a chart should translate its label positions without changing its
radial alignment or readability rotation. Motivation:
[Matplotlib #32911](https://github.com/matplotlib/matplotlib/issues/32911).

An independent angular calculation derives sector midpoints from approved
positive integer weights and start angle, with clockwise/counterclockwise
direction. Radius, label distance and center determine the label position.
Horizontal and vertical alignment and readable rotation are derived from
the radial direction, not the absolute page coordinates.

Actual released Matplotlib 3.11.0 and 3.11.2 each rendered 32 charts with
Agg: equal and unequal weights, two radii/start angles, origin and three
translated centers, both directions and both rotation settings.
The observed position and each alignment/rotation field are independently
checked; a separate local artist-control step sets the expected alignment
and rotation without changing position and redraws the chart.

| Per version | Native | Independent artist control |
|---|---:|---:|
| Charts | 32 | 32 |
| Incorrect charts | 24 | 0 |
| Incorrect label identities | 59 of 128 | 0 |
| Position differences | 0 | 0 |
| Horizontal alignment differences | 46 | 0 |
| Vertical alignment differences | 24 | 0 |
| Rotation differences | 23 | 0 |

Across both versions, 64 original plots and 64 controlled redraws, 48 native
plots and 118 labels differ despite correct positions. The control illustrates
center-relative geometry; it is not an upstream submission or a guarantee
of collision-free text layout.

Run `python -S -B -m unittest test_pie_label_receipt` for the independent
checks. For native output, install a pinned Matplotlib 3.11.0 or 3.11.2 with
NumPy 2.3.5 and run `python -B pie_label_replay.py`. The receipt covers
unexploded wedges, positive integer weights, positive radius/distance,
outer alignment, non-cardinal midpoints and rotation modulo 360 degrees.
Axes with nonuniform transforms, cardinal-boundary ties and general text
collisions are outside scope.
